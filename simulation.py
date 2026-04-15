#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pure RNG Agent Experiment v4.2
Fixed: seed safety, state machine, UI text wrapping
Added: CSV export, session ID, entropy visual feedback, skip options
"""

import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

import pygame
import numpy as np
import sys
import math
import time
import datetime
import json
import csv
import hashlib

# ─── Constants ───────────────────────────────────────────────────────────────
WIDTH, HEIGHT = 1000, 700
FPS = 60
ROBOT_SIZE = 6
CHICK_SIZE = 14
BASE_STEP = 4.0
MAX_TRAIL = 2000

ENTROPY_PHASE_DURATION = 12.0
RESULTS_LOG = "experiment_results.log"
TRAJECTORIES_DIR = "trajectories"
SAVE_TRAJECTORY = False  # Set True to save full trajectory JSON (large files!)
TRAJECTORY_SAMPLE_RATE = 5  # Save every N-th point if SAVE_TRAJECTORY=True

# Colors
BG = (15, 15, 25)
UI_BG = (25, 25, 40)
UI_BORDER = (60, 60, 80)
TEXT_MAIN = (230, 230, 240)
TEXT_DIM = (150, 150, 170)
ACCENT_BLUE = (0, 200, 255)
ACCENT_GREEN = (0, 255, 150)
ACCENT_RED = (255, 80, 80)
ACCENT_PURPLE = (180, 100, 255)
CHICK_COLOR = (255, 240, 100)
TRAIL_COLOR = (0, 180, 255)

# Localization
LANG = {
    'en': {
        'title': "Pure RNG Agent Experiment v4.2",
        'concept_title': "CONCEPT & HISTORY",
        'orig_exp': "Original (Peoc'h, 1986): Chicks imprinted on a robot driven by RNG. When watching, the robot statistically moved closer.",
        'our_exp': "Our version: Agent uses true random walk. NO code links it to your input. Goal: Use focused attention to bias its path toward the yellow target.",
        'stats_title': "REAL-TIME DATA",
        'steps': "Steps",
        'avg_dist': "Avg Distance",
        'bias': "Directional Bias",
        'bias_desc': "0.0 = Chaos | + = Drift to target | - = Drift away",
        'controls': "SPACE: Start/Stop | R: Reset | L: Lang | E: Export CSV | ESC: Quit",
        'status_stop': "PAUSED — Focus intention",
        'status_run': "RUNNING — Observe trajectory",
        'menu_title': "Choose experiment duration",
        'menu_10': "[1] — 10 seconds",
        'menu_20': "[2] — 20 seconds",
        'menu_manual': "[3] — Manual stop (SPACE)",
        'menu_back': "[ESC] — Exit",
        'entropy_title': "PRESS ANY KEYS to add human entropy!",
        'entropy_skip': "SPACE or ESC to skip",
        'entropy_progress': "Time remaining",
        'results_title': "EXPERIMENT RESULT",
        'press_r': "[R] — New experiment | [B] — Back to menu | [E] — Export CSV",
        'exported': "Exported to:",
        'session_id': "Session ID",
        'entropy_count': "Keystrokes collected"
    },
    'ru': {
        'title': "Эксперимент: Чистый Случайный Агент v4.2",
        'concept_title': "КОНЦЕПЦИЯ И ИСТОРИЯ",
        'orig_exp': "Оригинал (Пеос, 1986): Цыплята импринтировались на роботе с ГСЧ. При наблюдении робот статистически смещался к ним.",
        'our_exp': "Наша версия: Агент использует честный случайный процесс. В коде НЕТ связи с вводом. Цель: ментальным усилием сместить траекторию к жёлтой цели.",
        'stats_title': "ТЕКУЩИЕ ДАННЫЕ",
        'steps': "Шагов",
        'avg_dist': "Ср. дистанция",
        'bias': "Направленность",
        'bias_desc': "0.0 = Хаос | + = Дрейф к цели | - = Дрейф от цели",
        'controls': "SPACE: Старт/Стоп | R: Сброс | L: Язык | E: Экспорт CSV | ESC: Выход",
        'status_stop': "ПАУЗА — Сфокусируйте намерение",
        'status_run': "ИДЁТ ЭКСПЕРИМЕНТ — Наблюдайте",
        'menu_title': "Выберите длительность эксперимента",
        'menu_10': "[1] — 10 секунд",
        'menu_20': "[2] — 20 секунд",
        'menu_manual': "[3] — Ручная остановка (SPACE)",
        'menu_back': "[ESC] — Выход",
        'entropy_title': "ЖМИ ЛЮБЫЕ КЛАВИШИ для человеческого шума! L - смена языка",
        'entropy_skip': "SPACE или ESC — пропустить",
        'entropy_progress': "Осталось времени",
        'results_title': "РЕЗУЛЬТАТ ЭКСПЕРИМЕНТА",
        'press_r': "[R] — Новый | [B] — В меню | [E] — Экспорт CSV",
        'exported': "Экспортировано в:",
        'session_id': "ID сессии",
        'entropy_count': "Нажатий собрано"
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
        self.font_big = pygame.font.SysFont("DejaVu Sans Mono", 24, bold=True)
        self.font_result = pygame.font.SysFont("DejaVu Sans Mono", 20, bold=True)

        self.lang = 'ru'
        self.state = 'menu'  # menu, entropy, running, results
        self.duration_choice = None
        self.start_time = 0
        self.entropy_start = 0
        self.entropy_presses = 0
        self.trajectory = []
        self.session_id = ""

        os.makedirs(TRAJECTORIES_DIR, exist_ok=True)
        self.reset()

    def reset(self):
        self.robot_pos = np.array([WIDTH / 2, HEIGHT / 2], dtype=float)
        self.chick_pos = np.array([200.0, HEIGHT / 2], dtype=float)
        self.trail = []
        self.trajectory = []

        self.is_running = False
        self.steps = 0
        self.avg_dist = 0.0
        self.bias_ema = 0.0

        self.state = 'menu'
        self.duration_choice = None
        self.start_time = 0
        self.entropy_start = 0
        self.entropy_presses = 0
        self.session_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:8]

    def get_lang(self):
        return LANG[self.lang]

    def collect_entropy(self):
        """Collect human keyboard entropy for RNG seeding"""
        elapsed = time.time() - self.entropy_start
        if elapsed > ENTROPY_PHASE_DURATION:
            # Robust 32-bit positive seed from time + keystrokes
            seed = abs(int(time.time() * 1_000_000) ^ (self.entropy_presses * 12345))
            seed = seed & 0xFFFFFFFF  # Ensure 32-bit
            np.random.seed(seed)
            return True
        return False

    def physics_step(self):
        # Pure uniform random direction
        angle = np.random.uniform(0, 2 * math.pi)
        step_vec = np.array([math.cos(angle), math.sin(angle)]) * BASE_STEP
        self.robot_pos += step_vec

        # Boundary bounce
        self.robot_pos[0] = np.clip(self.robot_pos[0], ROBOT_SIZE, WIDTH - ROBOT_SIZE)
        self.robot_pos[1] = np.clip(self.robot_pos[1], ROBOT_SIZE, HEIGHT - ROBOT_SIZE)

        # Trail
        self.trail.append(self.robot_pos.copy())
        if len(self.trail) > MAX_TRAIL:
            self.trail.pop(0)

        # Trajectory logging (sampled)
        if SAVE_TRAJECTORY and self.steps % TRAJECTORY_SAMPLE_RATE == 0:
            self.trajectory.append({
                "step": self.steps,
                "x": float(self.robot_pos[0]),
                "y": float(self.robot_pos[1])
            })

        # Metrics
        dist = np.linalg.norm(self.chick_pos - self.robot_pos)
        self.avg_dist = self.avg_dist * 0.99 + dist * 0.01

        if dist > 1.0:
            dir_target = (self.chick_pos - self.robot_pos) / dist
            dir_step = step_vec / BASE_STEP
            cos_sim = np.dot(dir_step, dir_target)
            self.bias_ema = self.bias_ema * 0.995 + cos_sim * 0.005

        self.steps += 1

    def export_session_csv(self, filename=None):
        """Export session metrics to CSV"""
        if filename is None:
            ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            filename = f"session_{self.session_id}_{ts}.csv"
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['session_id', 'timestamp', 'duration_choice', 'steps', 
                               'final_bias', 'avg_dist', 'entropy_presses', 'lang'])
                writer.writerow([
                    self.session_id,
                    datetime.datetime.now().isoformat(),
                    self.duration_choice or 'manual',
                    self.steps,
                    f"{self.bias_ema:+.5f}",
                    f"{self.avg_dist:.2f}",
                    self.entropy_presses,
                    self.lang
                ])
            return filename
        except Exception as e:
            print(f"Export error: {e}")
            return None

    def save_log_and_trajectory(self):
        if self.steps == 0:
            return
        
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Append to main log
        line = (f"{ts} | session={self.session_id} | bias={self.bias_ema:+.5f} | "
                f"steps={self.steps} | avg_dist={self.avg_dist:.2f} | "
                f"duration={self.duration_choice or 'manual'} | "
                f"entropy={self.entropy_presses} | lang={self.lang}\n")
        try:
            with open(RESULTS_LOG, "a", encoding="utf-8") as f:
                f.write(line)
        except Exception as e:
            print(f"Log write error: {e}")

        # Save trajectory JSON if enabled
        if SAVE_TRAJECTORY and self.trajectory:
            try:
                filename = f"{TRAJECTORIES_DIR}/traj_{self.session_id}.json"
                data = {
                    "session_id": self.session_id,
                    "timestamp": ts,
                    "duration_choice": self.duration_choice,
                    "final_bias": float(self.bias_ema),
                    "steps": self.steps,
                    "avg_dist": float(self.avg_dist),
                    "entropy_presses": self.entropy_presses,
                    "trajectory": self.trajectory
                }
                with open(filename, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Trajectory save error: {e}")

    def handle_input(self, event):
        """Unified input handler for all states"""
        if event.type != pygame.KEYDOWN:
            return

        # Global keys
        if event.key == pygame.K_ESCAPE:
            if self.state in ('menu', 'entropy'):
                self.save_log_and_trajectory()
                pygame.quit()
                sys.exit()
            elif self.state == 'running':
                self.is_running = False
                self.state = 'results'
                self.save_log_and_trajectory()
            elif self.state == 'results':
                self.state = 'menu'
            return

        if event.key == pygame.K_l:
            self.lang = 'en' if self.lang == 'ru' else 'ru'
            pygame.display.set_caption(LANG[self.lang]['title'])
            return

        if event.key == pygame.K_r and self.state == 'results':
            self.reset()
            return

        if event.key == pygame.K_b and self.state == 'results':
            self.state = 'menu'
            return

        if event.key == pygame.K_e and self.state == 'results':
            csv_file = self.export_session_csv()
            if csv_file:
                self.export_message = f"{LANG[self.lang]['exported']} {csv_file}"
                self.export_timer = time.time()
            return

        # State-specific handling
        if self.state == 'menu':
            if event.key == pygame.K_1:
                self.duration_choice = 10
                self._start_entropy_phase()
            elif event.key == pygame.K_2:
                self.duration_choice = 20
                self._start_entropy_phase()
            elif event.key == pygame.K_3:
                self.duration_choice = None  # manual
                self._start_entropy_phase()

        elif self.state == 'entropy':
            # Any key adds entropy
            self.entropy_presses += 1
            # Skip option
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._finish_entropy_phase()

        elif self.state == 'running':
            if event.key == pygame.K_SPACE:
                self.is_running = not self.is_running
                if not self.is_running:
                    self.state = 'results'
                    self.save_log_and_trajectory()

    def _start_entropy_phase(self):
        self.state = 'entropy'
        self.entropy_start = time.time()
        self.entropy_presses = 0

    def _finish_entropy_phase(self):
        # Apply seed and start experiment
        seed = abs(int(time.time() * 1_000_000) ^ (self.entropy_presses * 12345)) & 0xFFFFFFFF
        np.random.seed(seed)
        self.state = 'running'
        self.start_time = time.time()
        self.is_running = True
        self.trajectory = []  # Reset for this session

    def _wrap_text(self, text, font, max_width):
        """Simple word-wrap for UI panels"""
        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = current + word + " "
            if font.size(test)[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current.strip())
                current = word + " "
        if current:
            lines.append(current.strip())
        return lines

    def draw_menu(self):
        self.screen.fill(BG)
        loc = self.get_lang()
        
        title = self.font_big.render(loc['menu_title'], True, ACCENT_GREEN)
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 150))
        
        options = [loc['menu_10'], loc['menu_20'], loc['menu_manual'], loc['menu_back']]
        colors = [ACCENT_BLUE, ACCENT_BLUE, ACCENT_BLUE, ACCENT_RED]
        
        for i, (opt, col) in enumerate(zip(options, colors)):
            txt = self.font_ui.render(opt, True, col)
            self.screen.blit(txt, (WIDTH//2 - 180, 240 + i*45))
        
        hint = self.font_small.render(f"Session ID: {self.session_id}", True, TEXT_DIM)
        self.screen.blit(hint, (WIDTH//2 - 80, 450))
        
        pygame.display.flip()

    def draw_entropy_screen(self):
        self.screen.fill(BG)
        loc = self.get_lang()
        elapsed = time.time() - self.entropy_start
        remaining = max(0, int(ENTROPY_PHASE_DURATION - elapsed))
        
        # Title
        title = self.font_big.render(loc['entropy_title'], True, ACCENT_RED)
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))
        
        # Counter with animation
        pulse = 0.5 + 0.5 * math.sin(time.time() * 10)
        count_color = (255, int(150 + 100*pulse), int(150 + 100*pulse))
        counter = self.font_result.render(f"{loc['entropy_count']}: {self.entropy_presses}", True, count_color)
        self.screen.blit(counter, (WIDTH//2 - counter.get_width()//2, 200))
        
        # Progress bar
        bar_w, bar_h = 300, 20
        bar_x, bar_y = WIDTH//2 - bar_w//2, 280
        progress = 1.0 - (remaining / ENTROPY_PHASE_DURATION)
        pygame.draw.rect(self.screen, UI_BG, (bar_x, bar_y, bar_w, bar_h), border_radius=10)
        pygame.draw.rect(self.screen, ACCENT_GREEN, (bar_x, bar_y, int(bar_w * progress), bar_h), border_radius=10)
        pygame.draw.rect(self.screen, UI_BORDER, (bar_x, bar_y, bar_w, bar_h), 2, border_radius=10)
        
        time_txt = self.font_small.render(f"{loc['entropy_progress']}: {remaining}s", True, TEXT_DIM)
        self.screen.blit(time_txt, (WIDTH//2 - time_txt.get_width()//2, bar_y + bar_h + 5))
        
        # Skip hint
        skip = self.font_small.render(loc['entropy_skip'], True, TEXT_DIM)
        self.screen.blit(skip, (WIDTH//2 - skip.get_width()//2, 340))
        
        pygame.display.flip()

    def draw_results(self):
        self.screen.fill(BG)
        loc = self.get_lang()
        
        # Header
        title = self.font_big.render(loc['results_title'], True, ACCENT_GREEN)
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 60))
        
        # Session ID
        sid = self.font_small.render(f"{loc['session_id']}: {self.session_id}", True, TEXT_DIM)
        self.screen.blit(sid, (WIDTH//2 - sid.get_width()//2, 95))
        
        # Main metric: Bias
        bias_str = f"{self.bias_ema:+.4f}"
        bias_color = ACCENT_GREEN if self.bias_ema > 0.01 else ACCENT_RED if self.bias_ema < -0.01 else TEXT_MAIN
        bias_txt = self.font_result.render(f"{loc['bias']}: {bias_str}", True, bias_color)
        self.screen.blit(bias_txt, (WIDTH//2 - bias_txt.get_width()//2, 140))
        
        # Interpretation
        if abs(self.bias_ema) < 0.005:
            comment = "✓ Чистая случайность" if self.lang == 'ru' else "✓ Pure randomness"
            comment_col = ACCENT_BLUE
        elif self.bias_ema > 0.02:
            comment = "→ Дрейф к цели!" if self.lang == 'ru' else "→ Drift toward target!"
            comment_col = ACCENT_GREEN
        elif self.bias_ema < -0.02:
            comment = "← Дрейф от цели" if self.lang == 'ru' else "← Drift away"
            comment_col = ACCENT_RED
        else:
            comment = "· Лёгкий сдвиг" if self.lang == 'ru' else "· Mild bias"
            comment_col = TEXT_MAIN
            
        comment_txt = self.font_ui.render(comment, True, comment_col)
        self.screen.blit(comment_txt, (WIDTH//2 - comment_txt.get_width()//2, 185))
        
        # Secondary stats
        stats = [
            f"{loc['steps']}: {self.steps}",
            f"{loc['avg_dist']}: {self.avg_dist:.1f}",
            f"{loc['entropy_count']}: {self.entropy_presses}"
        ]
        for i, stat in enumerate(stats):
            txt = self.font_small.render(stat, True, TEXT_DIM)
            self.screen.blit(txt, (WIDTH//2 - txt.get_width()//2, 230 + i*22))
        
        # Export message (temporary)
        if hasattr(self, 'export_message') and time.time() - getattr(self, 'export_timer', 0) < 3:
            exp_txt = self.font_small.render(self.export_message, True, ACCENT_PURPLE)
            self.screen.blit(exp_txt, (WIDTH//2 - exp_txt.get_width()//2, 320))
        
        # Controls
        controls = self.font_small.render(loc['press_r'], True, TEXT_DIM)
        self.screen.blit(controls, (WIDTH//2 - controls.get_width()//2, HEIGHT - 50))
        
        pygame.display.flip()

    def draw(self):
        """Main experiment screen"""
        self.screen.fill(BG)
        loc = self.get_lang()

        # Entities
        pygame.draw.circle(self.screen, CHICK_COLOR, self.chick_pos.astype(int), CHICK_SIZE)
        pygame.draw.circle(self.screen, (200, 180, 50), self.chick_pos.astype(int), CHICK_SIZE + 4, 2)
        pygame.draw.circle(self.screen, ACCENT_RED, self.robot_pos.astype(int), ROBOT_SIZE)

        # Trail (optimized)
        if len(self.trail) > 1:
            pts = np.array(self.trail[::4], dtype=int)  # Sample every 4th point for speed
            if len(pts) > 1:
                pygame.draw.aalines(self.screen, TRAIL_COLOR, False, pts, 1)

        # Panels
        self.draw_info_panel(loc)
        self.draw_stats_panel(loc)
        self.draw_footer(loc)
        
        pygame.display.flip()

    def draw_info_panel(self, loc):
        x, y, w, h = 20, 20, 340, 280
        pygame.draw.rect(self.screen, UI_BG, (x, y, w, h), border_radius=8)
        pygame.draw.rect(self.screen, UI_BORDER, (x, y, w, h), 2, border_radius=8)
        
        title = self.font_ui.render(loc['concept_title'], True, ACCENT_GREEN)
        self.screen.blit(title, (x + 12, y + 12))
        
        # Wrapped text
        lines = self._wrap_text(loc['orig_exp'], self.font_small, w - 24)
        cy = y + 35
        for line in lines[:4]:  # Limit to 4 lines
            txt = self.font_small.render("• " + line, True, TEXT_MAIN)
            self.screen.blit(txt, (x + 12, cy))
            cy += 18
            
        lines2 = self._wrap_text(loc['our_exp'], self.font_small, w - 24)
        for line in lines2[:3]:
            txt = self.font_small.render("→ " + line, True, ACCENT_BLUE)
            self.screen.blit(txt, (x + 12, cy))
            cy += 18

    def draw_stats_panel(self, loc):
        x, y, w, h = WIDTH - 360, 20, 340, 280
        pygame.draw.rect(self.screen, UI_BG, (x, y, w, h), border_radius=8)
        pygame.draw.rect(self.screen, UI_BORDER, (x, y, w, h), 2, border_radius=8)
        
        title = self.font_ui.render(loc['stats_title'], True, ACCENT_GREEN)
        self.screen.blit(title, (x + 12, y + 12))
        
        # Metrics
        metrics = [
            (loc['steps'], f"{self.steps}", TEXT_MAIN),
            (loc['avg_dist'], f"{self.avg_dist:.1f}", TEXT_MAIN),
            (loc['bias'], f"{self.bias_ema:+.4f}", 
             ACCENT_GREEN if self.bias_ema > 0.01 else ACCENT_RED if self.bias_ema < -0.01 else TEXT_MAIN),
        ]
        cy = y + 40
        for label, value, color in metrics:
            lbl = self.font_small.render(label, True, TEXT_DIM)
            val = self.font_ui.render(value, True, color)
            self.screen.blit(lbl, (x + 12, cy))
            self.screen.blit(val, (x + 12, cy + 18))
            cy += 45
        
        # Description
        desc_lines = self._wrap_text(loc['bias_desc'], self.font_small, w - 24)
        for line in desc_lines:
            txt = self.font_small.render(line, True, TEXT_DIM)
            self.screen.blit(txt, (x + 12, cy))
            cy += 16

    def draw_footer(self, loc):
        # Status
        status = loc['status_run'] if self.is_running else loc['status_stop']
        color = ACCENT_GREEN if self.is_running else ACCENT_RED
        txt = self.font_ui.render(status, True, color)
        self.screen.blit(txt, (20, HEIGHT - 40))
        
        # Controls hint
        controls = self.font_small.render(loc['controls'], True, TEXT_DIM)
        self.screen.blit(controls, (WIDTH - controls.get_width() - 20, HEIGHT - 40))

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.save_log_and_trajectory()
                    pygame.quit()
                    sys.exit()
                self.handle_input(event)

            # State machine
            if self.state == 'menu':
                self.draw_menu()
            elif self.state == 'entropy':
                if self.collect_entropy():
                    self._finish_entropy_phase()
                self.draw_entropy_screen()
            elif self.state == 'running':
                if self.is_running:
                    self.physics_step()
                    # Auto-stop for timed experiments
                    if self.duration_choice and (time.time() - self.start_time >= self.duration_choice):
                        self.is_running = False
                        self.state = 'results'
                        self.save_log_and_trajectory()
                self.draw()
            elif self.state == 'results':
                self.draw_results()

            self.clock.tick(FPS)


if __name__ == "__main__":
    exp = Experiment()
    exp.run()