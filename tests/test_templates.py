from marketbot.templates import TemplateEngine


def test_list_templates():
    engine = TemplateEngine("templates")
    templates = engine.list_templates()
    assert "default" in templates
    assert "product_launch" in templates
    assert "promotion" in templates


def test_render_default():
    engine = TemplateEngine("templates")
    result = engine.render("default", headline="Test!", body="Hello world", hashtags="#test")
    assert "Test!" in result
    assert "Hello world" in result
    assert "#test" in result


def test_render_with_defaults():
    engine = TemplateEngine("templates")
    result = engine.render("default")
    assert "Check this out!" in result
    assert "#marketing" in result
