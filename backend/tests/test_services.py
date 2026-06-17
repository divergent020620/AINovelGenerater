from app.services.word_counter import WordCounter
from app.engines.banned_patterns import BannedPatternScanner


def test_word_count():
    assert WordCounter.count("Hello世界这是一个测试abc") == 8
    assert WordCounter.count("") == 0
    assert WordCounter.count("Hello World! @#$%") == 0
    assert WordCounter.count("这是一段中文文本用于测试") == 12


def test_word_count_check():
    wc = WordCounter()
    assert wc.check(3000, 3000)["ok"] is True
    assert wc.check(2500, 3000)["ok"] is True   # -16.7% within range
    assert wc.check(3600, 3000)["ok"] is True    # +20% boundary
    assert wc.check(2000, 3000)["ok"] is False   # -33.3% out of range
    assert wc.check(4000, 3000)["ok"] is False   # +33.3% out of range
    assert wc.check(100, 0)["ok"] is True        # zero target returns OK


def test_banned_pattern_scan():
    scanner = BannedPatternScanner()
    findings = scanner.scan("在这个奇幻的世界里，少年踏上了修炼之路。")
    assert any("开篇套话" in f["reason"] for f in findings)

    findings2 = scanner.scan("他望着远方，目光坚定如铁。风吹过草原，少年握紧了剑。")
    assert len(findings2) == 0

    findings3 = scanner.scan("然而他并不知道危险将近。与此同时，远处传来脚步声。")
    assert any("上帝视角预告" in f["reason"] for f in findings3)
    assert any("作文连接词" in f["reason"] for f in findings3)


def test_banned_pattern_line_numbers():
    scanner = BannedPatternScanner()
    text = "第一行\n在这个奇幻的世界里\n第三行\n然而他并不知道危险将近"
    findings = scanner.scan(text)
    lines_found = {f["line"] for f in findings}
    assert 2 in lines_found        # "在这个奇幻的世界里" on line 2
    assert 4 in lines_found        # "然而他并不知道" on line 4
