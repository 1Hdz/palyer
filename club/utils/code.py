# -*- coding: utf-8 -*-
"""图片验证码：动态生成、可点击刷新"""
import random

from PIL import Image, ImageDraw, ImageFont, ImageFilter


def check_code(width=128, height=40, char_length=5, font_size=26):
    code = []
    img = Image.new(mode='RGB', size=(width, height), color=(252, 250, 246))
    draw = ImageDraw.Draw(img, mode='RGB')

    def rnd_char():
        return chr(random.randint(65, 90))

    def rnd_color():
        return (random.randint(10, 120), random.randint(10, 100), random.randint(20, 130))

    font = None
    for path in ['C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/arial.ttf', 'arial.ttf']:
        try:
            font = ImageFont.truetype(path, font_size)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    for i in range(char_length):
        char = rnd_char()
        code.append(char)
        x = i * width / char_length + random.randint(4, 8)
        y = random.randint(0, 8)
        draw.text([x, y], char, font=font, fill=rnd_color())

    for _ in range(46):
        draw.point([random.randint(0, width), random.randint(0, height)], fill=rnd_color())

    for _ in range(4):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        draw.line((x1, y1, x2, y2), fill=rnd_color())

    img = img.filter(ImageFilter.EDGE_ENHANCE)
    return img, ''.join(code)
