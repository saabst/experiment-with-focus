#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pure Stochastic Agent Experiment v3
No algorithmic bias. The agent is truly random. 
The user tests their ability to influence the trajectory mentally.
"""

import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

import pygame
import numpy as np
import sys
import math

# ─── Constants ───────────────────────────────────────────────────────────────
WIDTH, HEIGHT = 1000, 700
FPS = 60
ROBOT_SIZE = 6
CHICK_SIZE = 14
BASE_STEP = 4.0
MAX_TRAIL = 2000

# Colors
BG = (15, 15, 25)
UI_BG = (25, 25, 40)
TEXT_MAIN = (230, 230, 240)
TEXT_DIM = (150, 150, 170)
ACCENT_BLUE = (0, 200, 255)
ACCENT_GREEN = (0, 255, 150)
ACCENT_RED = (255, 80, 80)
CHICK_COLOR = (255, 240, 100)
TRAIL_COLOR = (0, 180, 255)

# Localization
LANG = {
    'en': {
        'title': "Pure RNG Agent Experiment",
        'concept_title': "CONCEPT & HISTORY",
        'orig_exp': "Original Experiment (Peoc'h, 1986): Chicks imprinted on a robot. The robot, driven by a Random Number Generator (RNG), statistically moved closer to the chicks when they were watching it.",
        'our_exp': "Our Experiment: The agent on screen uses a true stochastic process (Random Walk). It has NO code linking it to your input. Your goal: Use focused attention ('thought') to bias its random path towards the yellow target.",
        'stats_title': "REAL-TIME DATA",
        'steps': "Steps Taken",
        'avg_dist': "Avg Distance to Target",
        'bias': "Directional Bias (-1 to 1)",
        'bias_desc': "0.0 = Pure Chaos | >0.0 = Drift Towards Target",
        'controls': "SPACE: Start/Stop | R: Reset | L: Lang | ESC: Quit",
        'status_stop': "PAUSED - Focus your intention",
        'status_run': "RUNNING - Observe the trajectory"
    },
    'ru': {
        'title': "Эксперимент: Чистый Случайный Агент",
        'concept_title': "КОНЦЕПЦИЯ И ИСТОРИЯ",
        'orig_exp': "Оригинал (Пеос, 1986): Цыплята импринтировались на роботе. Робот, управляемый ГСЧ, статистически чаще оказывался рядом с цыплятами, когда те его наблюдали.",
        'our_exp': "Наш эксперимент: Агент на экране использует честный случайный процесс. В коде НЕТ связи с вашим вводом. Ваша цель: Ментальным усилием сместить его хаотичную траекторию к жёлтой цели.",
        'stats_title': "ТЕКУЩИЕ ДАННЫЕ",
        'steps': "Шагов сделано",
        'avg_dist': "Ср. дистанция до цели",
        'bias': "Направленность (-1 до 1)",
        'bias_desc': "0.0 = Чистый Хаос | >0.0 = Дрейф к цели",
        'controls': "SPACE: Старт/Стоп | R: Сброс | L: Язык | ESC: Выход",
        'status_stop': "ПАУЗА - Сфокусируйте намерение",
        'status_run': "ИДЁТ ЭКСПЕРИМЕНТ - Наблюдайте"
    }
}

class Experiment:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(LANG['en']['title'])
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        
        self.font_ui = pygame.font.SysFont("DejaVu Sans Mono", 16)
        self.font_small = pygame.font.SysFont("DejaVu Sans Mono", 13)
        
        self.lang = 'en'
        self.reset()

    def reset(self):
        self.robot_pos = np.array([WIDTH / 2, HEIGHT / 2], dtype=float)
        self.robot_vel = np.array([0.0, 0.0], dtype=float)
        self.chick_pos = np.array([200.0, HEIGHT / 2], dtype=float)
        self.trail = []
        
        self.is_running = False
        self.steps = 0
        self.avg_dist = 0.0
        self.bias_ema = 0.0 # Exponential Moving Average of Cosine Similarity

    def get_lang(self):
        return LANG[self.lang]

    def physics_step(self):
        # 1. Pure Random Direction (Von Mises with kappa=0 is Uniform)
        angle = np.random.uniform(0, 2 * math.pi)
        
        # 2. Step Vector
        step_vec = np.array([math.cos(angle), math.sin(angle)]) * BASE_STEP
        
        # 3. Update Position
        self.robot_pos += step_vec

        # 4. Boundaries (Wrap-around or Bounce? Let's Bounce for containment)
        for i in range(2):
            limit = [WIDTH, HEIGHT][i]
            if self.robot_pos[i] < ROBOT_SIZE:
                self.robot_pos[i] = ROBOT_SIZE
            elif self.robot_pos[i] > limit - ROBOT_SIZE:
                self.robot_pos[i] = limit - ROBOT_SIZE

        # 5. Trail
        self.trail.append(self.robot_pos.copy())
        if len(self.trail) > MAX_TRAIL:
            self.trail.pop(0)

        # 6. Metrics Calculation
        dist = np.linalg.norm(self.chick_pos - self.robot_pos)
        self.avg_dist = self.avg_dist * 0.99 + dist * 0.01
        
        # Bias: Dot product of (Random Step) and (Vector to Target)
        # If positive, the random step happened to be towards the target
        if dist > 1.0:
            dir_target = (self.chick_pos - self.robot_pos) / dist
            dir_step = step_vec / BASE_STEP
            cos_sim = np.dot(dir_step, dir_target)
            # We average this. If pure random, it should converge to 0.
            # If influenced, it might stay > 0.
            self.bias_ema = self.bias_ema * 0.995 + cos_sim * 0.005
            
        self.steps += 1

    def draw(self):
        self.screen.fill(BG)
        loc = self.get_lang()

        # --- Draw Entities ---
        # Chick (Target)
        pygame.draw.circle(self.screen, CHICK_COLOR, self.chick_pos.astype(int), CHICK_SIZE)
        pygame.draw.circle(self.screen, (200, 180, 50), self.chick_pos.astype(int), CHICK_SIZE+4, 2)
        
        # Robot
        pygame.draw.circle(self.screen, ACCENT_RED, self.robot_pos.astype(int), ROBOT_SIZE)

        # Trail
        if len(self.trail) > 1:
            pts = np.array(self.trail[::3], dtype=int)
            if len(pts) > 1:
                pygame.draw.aalines(self.screen, TRAIL_COLOR, False, pts, 1)

        # --- UI Panels ---
        self.draw_info_panel(loc)
        self.draw_stats_panel(loc)
        self.draw_footer(loc)
        
        pygame.display.flip()

    def draw_info_panel(self, loc):
        # Left Panel: Concept
        x, y = 20, 20
        w, h = 350, 300
        
        pygame.draw.rect(self.screen, UI_BG, (x, y, w, h), border_radius=8)
        pygame.draw.rect(self.screen, (60, 60, 80), (x, y, w, h), 2, border_radius=8)
        
        title = self.font_ui.render(loc['concept_title'], True, ACCENT_GREEN)
        self.screen.blit(title, (x+15, y+15))
        
        # Text wrapping helper
        def draw_text(text, start_y, font, color):
            words = text.split(' ')
            line = ""
            cy = start_y
            for word in words:
                test_line = line + word + " "
                if font.size(test_line)[0] > w - 30:
                    surf = font.render(line, True, color)
                    self.screen.blit(surf, (x+15, cy))
                    line = word + " "
                    cy += 20
                else:
                    line = test_line
            if line:
                surf = font.render(line, True, color)
                self.screen.blit(surf, (x+15, cy))
            return cy + 25

        next_y = draw_text(loc['orig_exp'], y+45, self.font_small, TEXT_MAIN)
        next_y = draw_text(loc['our_exp'], next_y + 10, self.font_small, ACCENT_BLUE)

    def draw_stats_panel(self, loc):
        # Right Panel: Stats
        x, y = WIDTH - 370, 20
        w, h = 350, 300
        
        pygame.draw.rect(self.screen, UI_BG, (x, y, w, h), border_radius=8)
        pygame.draw.rect(self.screen, (60, 60, 80), (x, y, w, h), 2, border_radius=8)
        
        title = self.font_ui.render(loc['stats_title'], True, ACCENT_GREEN)
        self.screen.blit(title, (x+15, y+15))
        
        cy = y + 50
        stats = [
            (loc['steps'], f"{self.steps}"),
            (loc['avg_dist'], f"{self.avg_dist:.1f} px"),
            (loc['bias'], f"{self.bias_ema:.4f}"),
        ]
        
        for label, value in stats:
            lbl = self.font_small.render(label, True, TEXT_DIM)
            val = self.font_ui.render(value, True, TEXT_MAIN)
            self.screen.blit(lbl, (x+15, cy))
            self.screen.blit(val, (x+15, cy+20))
            cy += 50
            
        desc = self.font_small.render(loc['bias_desc'], True, TEXT_DIM)
        self.screen.blit(desc, (x+15, cy))

    def draw_footer(self, loc):
        # Bottom Bar
        status_txt = loc['status_run'] if self.is_running else loc['status_stop']
        color = ACCENT_GREEN if self.is_running else ACCENT_RED
        txt = self.font_ui.render(status_txt, True, color)
        self.screen.blit(txt, (WIDTH//2 - txt.get_width()//2, HEIGHT - 60))
        
        ctrl = self.font_small.render(loc['controls'], True, TEXT_DIM)
        self.screen.blit(ctrl, (WIDTH//2 - ctrl.get_width()//2, HEIGHT - 30))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_SPACE:
                    self.is_running = not self.is_running
                elif event.key == pygame.K_r:
                    self.reset()
                elif event.key == pygame.K_l:
                    self.lang = 'ru' if self.lang == 'en' else 'en'
                    pygame.display.set_caption(LANG[self.lang]['title'])
        return True

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            
            if self.is_running:
                self.physics_step()
                
            self.clock.tick(FPS)
            self.draw()
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    Experiment().run()