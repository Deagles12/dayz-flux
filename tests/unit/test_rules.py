from flux_analyzer.lexer import lex
from flux_analyzer.parser import parse
from flux_analyzer.rules import detect_class, detect_method


def build(src: str):
    result = lex(src)
    return parse("<fixture>", "fixture.c", src, result.tokens, result.directives,
                 result.line_count, result.warnings)


def findings_for(src: str):
    pf = build(src)
    out = []
    for cls in pf.classes:
        out.extend(detect_class(pf, cls))
    for method in pf.methods:
        out.extend(detect_method(pf, method))
    return out


def rules(src: str) -> set[str]:
    return {f.rule_id for f in findings_for(src)}


def test_config_lookup_inside_loop_is_detected():
    src = """
    class A {
        void Tick(float ts) {
            for (int i = 0; i < 5; i++) {
                string s = GetGame().ConfigGetString("CfgVehicles X");
            }
        }
    };
    """
    found = rules(src)
    assert "FLX-R003" in found


def test_config_child_enumeration_is_not_ranked_as_redundant_lookup():
    src = """
    class A {
        void Enumerate(string path, int count) {
            for (int i = 0; i < count; i++) {
                string child;
                GetGame().ConfigGetChildName(path, i, child);
            }
        }
    };
    """
    fs = findings_for(src)
    ids = {finding.rule_id for finding in fs}
    assert "FLX-R033" in ids
    assert "FLX-R003" not in ids


def test_getgame_in_loop_is_detected_once():
    src = """
    class A {
        void Tick(float ts) {
            for (int i = 0; i < 5; i++) {
                GetGame().GetPlayer();
            }
        }
    };
    """
    fs = findings_for(src)
    r1 = [f for f in fs if f.rule_id == "FLX-R001"]
    assert len(r1) == 1
    assert r1[0].count == 1
    assert r1[0].in_loop


def test_allocation_in_loop_is_detected():
    src = """
    class A {
        void Tick(float ts) {
            foreach (string key : m_Keys) {
                array<string> tmp = new array<string>();
            }
        }
    };
    """
    assert "FLX-R004" in rules(src)


def test_forbidden_guarded_widget_mutation_is_not_unconditional():
    unguarded = """
    class A {
        override void Update(float ts) {
            m_W.SetText("x");
        }
    };
    """
    guarded = """
    class A {
        override void Update(float ts) {
            if (m_Value != 1) {
                m_W.SetText("x");
            }
        }
    };
    """
    assert "FLX-R012" in rules(unguarded)
    assert "FLX-R012" not in rules(guarded)


def test_nested_loop_detected():
    src = """
    class A {
        void Tick(float ts) {
            for (int i = 0; i < 3; i++) {
                for (int j = 0; j < 3; j++) {
                    Foo(i, j);
                }
            }
        }
    };
    """
    assert "FLX-R007" in rules(src)


def test_static_cache_without_eviction_is_flagged():
    src = """
    class CacheOwner {
        static ref map<string,int> s_Values = new map<string,int>();
        void Put(string k) {
            s_Values.Set(k, 1);
        }
    };
    """
    assert "FLX-R014" in rules(src)


def test_static_cache_with_eviction_is_not_flagged():
    src = """
    class CacheOwner {
        static ref map<string,int> s_Values = new map<string,int>();
        void Put(string k) {
            s_Values.Set(k, 1);
        }
        void Reset() {
            s_Values.Clear();
        }
    };
    """
    assert "FLX-R014" not in rules(src)


def test_cold_methods_are_marked():
    src = """
    class A {
        void LoadFromConfig() {
            for (int i = 0; i < 3; i++) {
                GetGame().ConfigGetString("x");
            }
        }
    };
    """
    fs = [f for f in findings_for(src) if f.rule_id == "FLX-R003"]
    assert fs and fs[0].cold_path


def test_empty_method_yields_no_perf_finding():
    src = "class A { void Nothing() { } };"
    assert findings_for(src) == []


def test_sibling_loops_and_config_variables_are_not_hot_calls():
    src = """class A {
        void Tick() {
            for (int i=0; i<5; i++) { int ConfigGetCount = i; } while (false) { Foo(); }
        }
    };"""
    assert not ({"FLX-R003", "FLX-R007"} & rules(src))
    assert "FLX-R007" in rules(src.replace("} while (false) { Foo(); }", "while (false) { Foo(); } }"))
