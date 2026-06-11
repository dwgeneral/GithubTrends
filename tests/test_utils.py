from githubtrend.utils import parse_count, slugify


def test_parse_count_plain_and_suffixes():
    assert parse_count("1,234") == 1234
    assert parse_count("2.5k stars") == 2500
    assert parse_count("1.2m") == 1_200_000


def test_slugify_keeps_chinese_and_ascii():
    assert slugify("Hello, 世界!") == "hello-世界"

