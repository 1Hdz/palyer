# -*- coding: utf-8 -*-
"""密码哈希（PBKDF2，禁止明文存储）"""
from django.contrib.auth.hashers import make_password, check_password


def hash_password(raw_password):
    return make_password(raw_password)


def verify_password(raw_password, encoded_password):
    try:
        return check_password(raw_password, encoded_password)
    except Exception:
        return False
