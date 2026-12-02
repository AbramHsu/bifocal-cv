from app.services.evidence import *


def test_quote_ignores_whitespace():
    assert quote_supported("负责 订单 系统", "我负责订单\n系统开发")


def test_quote_missing_is_false():
    assert not quote_supported("负责支付系统", "我负责订单系统")


def test_invented_number_is_flagged():
    issues = check_facts({"experience": [{"bullets": ["QPS 提升 300%"]}]}, build_fact_sets({}, ""), "QPS 提升 20%")
    assert issues and issues[0]["status"] == "unsupported"


def test_role_inflation_is_flagged():
    issues = check_role_inflation("参与订单系统", "负责订单系统")
    assert issues
