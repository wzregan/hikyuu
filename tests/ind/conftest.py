#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pytest 共享 fixture：hikyuu 初始化、股票池、参考日期等
"""
import pytest
from hikyuu.interactive import *


@pytest.fixture(scope="session", autouse=True)
def hikyuu_session():
    """全局初始化 hikyuu（整个测试 session 只执行一次）"""
    sm = StockManager.instance()
    yield sm


@pytest.fixture(scope="session")
def sm():
    """返回 StockManager 实例"""
    return StockManager.instance()


@pytest.fixture(scope="session")
def stk_pool_200():
    """200 只 A 股的股票池"""
    _sm = StockManager.instance()
    return [s for s in _sm if s.valid and s.type == constant.STOCKTYPE_A][:200]


@pytest.fixture(scope="session")
def stk_pool_100():
    """100 只 A 股的股票池"""
    _sm = StockManager.instance()
    return [s for s in _sm if s.valid and s.type == constant.STOCKTYPE_A][:100]


@pytest.fixture(scope="session")
def stk_pool_20():
    """20 只 A 股的股票池"""
    _sm = StockManager.instance()
    return [s for s in _sm if s.valid and s.type == constant.STOCKTYPE_A][:20]
