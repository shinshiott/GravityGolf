"""
효과음 — 파일 없이 코드로 소리 파형을 만든다  —  [내 구현, 물리와 무관]

소리 장치가 없거나 실패해도 게임은 그대로 돌아가도록 모든 곳을 try 로 감쌌다.
"""
import math
import random
from array import array

import pygame

RATE = 22050


def _tone(parts, volume=0.5):
    """parts: [(주파수 Hz, 길이 초, 잡음 비율)] 를 이어 붙인 소리. 끝으로 갈수록 작아진다."""
    data = array("h")
    for freq, length, noise in parts:
        n = int(RATE * length)
        for i in range(n):
            env = (1 - i / n) ** 2
            v = math.sin(2 * math.pi * freq * i / RATE) * (1 - noise) + random.uniform(-1, 1) * noise
            data.append(int(32767 * volume * env * v))
    return data


class Sounds:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.bank = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            freq, size, channels = pygame.mixer.get_init()
            recipes = {
                "hit": [(900, 0.05, 0.6), (420, 0.06, 0.2)],
                "land": [(110, 0.12, 0.5)],
                "hole": [(660, 0.12, 0.0), (880, 0.12, 0.0), (1320, 0.28, 0.0)],
                "ob": [(160, 0.18, 0.3), (120, 0.25, 0.3)],
                "click": [(1200, 0.03, 0.1)],
            }
            for name, parts in recipes.items():
                mono = _tone(parts)
                if channels == 2:                       # 스테레오 장치면 좌우로 복제
                    stereo = array("h")
                    for s in mono:
                        stereo.append(s)
                        stereo.append(s)
                    mono = stereo
                self.bank[name] = pygame.mixer.Sound(buffer=mono.tobytes())
                self.bank[name].set_volume(0.35)
            self.enabled = True
        except Exception:
            self.enabled = False

    def play(self, name, volume=1.0):
        if not self.enabled or self.muted or name not in self.bank:
            return
        try:
            s = self.bank[name]
            s.set_volume(0.35 * max(0.05, min(1.0, volume)))
            s.play()
        except Exception:
            pass
