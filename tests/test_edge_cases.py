import pytest

from workflow.atm import ATM, CannotDispenseError, InsufficientFundsError, Tray
from workflow.stamping import Group, GroupIdStampingVisitor, Signature


def add(a, b):
    return a + b


def test_empty_atm():
    atm = ATM({})
    assert atm.balance == 0
    assert atm.notes() == {}
    with pytest.raises(InsufficientFundsError):
        atm.withdraw(50)


def test_negative_withdrawal_raises_value_error():
    atm = ATM({100: 2})
    with pytest.raises(ValueError):
        atm.withdraw(-100)


def test_multi_tray_backtracking():
    atm = ATM({100: 1, 50: 1, 20: 3})
    assert atm.withdraw(110) == {50: 1, 20: 3}
    assert atm.notes() == {100: 1, 50: 0, 20: 0}


def test_tray_plan_backtracking_without_mutating_counts():
    t50 = Tray(50, 1)
    t20 = Tray(20, 3)
    t50.set_next(t20)
    assert t50.plan(60) == {20: 3}
    assert t50.count == 1
    assert t20.count == 3
    with pytest.raises(CannotDispenseError):
        t50.plan(80)


def test_group_len_is_direct_task_count():
    inner = Group(Signature(add, 1, 2), Signature(add, 3, 4))
    outer = Group(Signature(add, 0, 0), inner)
    assert len(inner) == 2
    assert len(outer) == 2


def test_deeply_nested_group_keeps_outer_group_id():
    leaf = Signature(add, 5, 6)
    level2 = Group(leaf)
    level1 = Group(level2)
    outer = Group(level1)
    assert outer.apply() == [[[11]]]
    assert level1.headers["group_id"] == outer.id
    assert level2.headers["group_id"] == outer.id
    assert leaf.headers["group_id"] == outer.id


def test_group_id_stamping_visitor_stamps_groups_and_signatures():
    leaf = Signature(add, 1, 2)
    inner = Group(leaf)
    outer = Group(inner)
    outer.stamp(GroupIdStampingVisitor("custom-id"))
    assert outer.headers["group_id"] == "custom-id"
    assert inner.headers["group_id"] == "custom-id"
    assert leaf.headers["group_id"] == "custom-id"
