"""clubms 包初始化。

Django 的 MySQL 后端默认导入 MySQLdb；Windows 下 mysqlclient 常因缺少
编译环境装不上，这里统一用 PyMySQL 顶替（两者 API 兼容）。
"""
import pymysql

pymysql.install_as_MySQLdb()
