from flux_analyzer.lexer import lex


def texts(source: str) -> list[str]:
    return [t.text for t in lex(source).tokens]


def test_comments_and_strings_do_not_produce_tokens():
    src = '''
    // GetGame() in a comment
    /* ConfigGetInt("x") in a block */
    string s = "GetPlayer() inside a string";
    int real = 1;
    '''
    t = texts(src)
    assert "GetGame" not in t
    assert "ConfigGetInt" not in t
    assert "GetPlayer" not in t
    assert "real" in t


def test_line_numbers_survive_block_comments_and_strings():
    src = 'int a;\n/* line2\nline3 */\nint b;\nstring s = "x\\ny";\nint c;\n'
    toks = lex(src).tokens
    by_text = {t.text: t.line for t in toks}
    assert by_text["a"] == 1
    assert by_text["b"] == 4
    assert by_text["c"] == 6


def test_preprocessor_directive_is_captured():
    src = "#ifdef SERVER\nint a;\n#endif\n"
    result = lex(src)
    assert len(result.directives) == 2
    assert result.directives[0].text.startswith("#ifdef")


def test_two_char_operators():
    assert ">=" in texts("if (a >= b) {}")
    assert "==" in texts("if (a == b) {}")


def test_unterminated_string_is_reported_not_crashing():
    result = lex('string s = "oops;\nint x;')
    assert any("unterminated string" in w for w in result.warnings)
