# -*- coding: utf-8 -*-
"""文件上传工具：头像、赛事 Logo 都走 Ajax 上传"""

import os
import time
import uuid

from django.conf import settings


def save_upload(file_obj, folder, allowed_ext=None, max_size_mb=4):
    """保存上传文件，返回可直接用于 media URL 的相对路径

    :param file_obj: request.FILES 中的文件对象
    :param folder: media 下的子目录，如 avatars
    :param allowed_ext: 允许的扩展名集合（小写，含点）
    :param max_size_mb: 最大体积
    :return: (相对路径, 错误信息)
    """
    if not file_obj:
        return None, '未选择文件'

    ext = os.path.splitext(file_obj.name)[1].lower()
    allowed_ext = allowed_ext or {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
    if ext not in allowed_ext:
        return None, '只支持 %s 格式' % '/'.join(sorted(allowed_ext))
    if file_obj.size > max_size_mb * 1024 * 1024:
        return None, '文件不能超过 %s MB' % max_size_mb

    filename = '%s%s' % (uuid.uuid4().hex[:12], ext)
    abs_dir = os.path.join(settings.MEDIA_ROOT, folder)
    os.makedirs(abs_dir, exist_ok=True)
    abs_path = os.path.join(abs_dir, filename)
    with open(abs_path, 'wb') as f:
        for chunk in file_obj.chunks():
            f.write(chunk)
    return '%s/%s' % (folder, filename), None


def remove_upload(rel_path):
    """删除媒体文件（忽略不存在的情况）"""
    if not rel_path:
        return
    abs_path = os.path.join(settings.MEDIA_ROOT, rel_path)
    if os.path.isfile(abs_path):
        try:
            os.remove(abs_path)
        except OSError:
            pass


def stamp_name(ext):
    return '%s_%s%s' % (time.strftime('%Y%m%d%H%M%S'), uuid.uuid4().hex[:6], ext)
