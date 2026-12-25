#!/usr/bin/env python3
"""Tools/sheet.py out.png a b c d : contact sheet of Saved/Shots images"""
import sys, os
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../Saved/Shots/'); im = [Image.open(D + n + '.png').convert('RGB').resize((1100, 619)) for n in sys.argv[2:]]
o = Image.new('RGB', (2200, 619 * ((len(im) + 1) // 2))); [o.paste(m, (i % 2 * 1100, i // 2 * 619)) for i, m in enumerate(im)]; o.save(sys.argv[1])
