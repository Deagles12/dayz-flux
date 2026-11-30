from flux_analyzer.lexer import lex
from flux_analyzer.parser import parse, enclosing_loops


def parse_src(src: str):
    result = lex(src)
    return parse("<fixture>", "fixture.c", src, result.tokens, result.directives,
                 result.line_count, result.warnings)


SRC = """
class BaseThing
{
    void BaseMethod() {}
};

class Foo extends BaseThing
{
    protected ref map<string,int> m_Cache = new map<string,int>();

    override void OnUpdate(float timeslice)
    {
        for (int i = 0; i < 10; i++)
        {
            for (int j = 0; j < 2; j++)
            {
                string s = GetGame().ConfigGetString("x");
            }
        }
        if (m_Cache.Count() > 4)
        {
            m_Cache.Clear();
        }
    }

    void Plain()
    {
        int x = 1;
    }
};
"""


def test_classes_and_inheritance():
    pf = parse_src(SRC)
    names = [c.name for c in pf.classes]
    assert "Foo" in names and "BaseThing" in names
    foo = next(c for c in pf.classes if c.name == "Foo")
    assert foo.base == "BaseThing"
    assert not foo.is_modded


def test_methods_are_owned_by_class():
    pf = parse_src(SRC)
    on_update = next(m for m in pf.methods if m.name == "OnUpdate")
    assert on_update.class_name == "Foo"
    assert on_update.return_type == "void"
    assert "override" in on_update.modifiers


def test_loops_are_nested_and_contain_the_line():
    pf = parse_src(SRC)
    on_update = next(m for m in pf.methods if m.name == "OnUpdate")
    target = next(t for t in pf.tokens if t.text == "ConfigGetString")
    loops = enclosing_loops(on_update, target.line)
    assert len(loops) == 2, [l.start_line for l in loops]


def test_method_end_line_is_after_body():
    pf = parse_src(SRC)
    plain = next(m for m in pf.methods if m.name == "Plain")
    assert plain.end_line >= plain.line
    assert pf.lines[plain.line - 1].strip().startswith("void Plain")


def test_rpc_and_event_handlers_are_not_frame_paths():
    pf = parse_src("""
    class A {
        void OnRPC() { }
        void OnEvent() { }
        void Update(float timeslice) { }
    };
    """)
    by_name = {method.name: method for method in pf.methods}
    assert not by_name["OnRPC"].is_frame_path
    assert not by_name["OnEvent"].is_frame_path
    assert by_name["Update"].is_frame_path
