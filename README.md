# Pure Stochastic Agent Experiment

An interactive tool for testing the hypothesis of **mental influence on random processes**. Unlike standard simulations, this agent is **not programmed to react** to your input. It moves using a true uniform random walk. The experiment relies entirely on your focus and the statistical data provided.

---

## 🇷🇺 Русский

Интерактивный инструмент для проверки гипотезы о **влиянии сознания на случайные процессы**. В отличие от обычных симуляций, этот агент **не запрограммирован реагировать** на ваш ввод. Он движется по честному равномерному случайному закону. Эксперимент целиком полагается на вашу концентрацию и предоставленные статистические данные.

---

## 🧠 The Concept / Концепция

### Original Experiment (Peoc'h, 1986)
French researcher René Peoc'h placed chicks near a robot driven by a Random Number Generator (RNG). When the chicks were isolated but could see the robot, the robot's path statistically deviated towards them, suggesting a non-local influence of their "attention" on the RNG.

### Our Digital Version
We removed the biological subject (you are the observer/influencer) and the physical robot. 
1. **The Agent:** Moves purely randomly. No code links it to your thoughts.
2. **The Goal:** Focus your intention on moving the red dot towards the yellow target.
3. **The Proof:** Watch the **"Directional Bias"** metric. In pure chaos, it hovers around `0.0000`. If your focus works, it should sustain a positive value (e.g., `+0.0500`).

---

## 🚀 How to Run / Как запустить

1.  **Install Dependencies:**
    ```bash
    pip install pygame numpy
    ```
2.  **Run:**
    ```bash
    python3 simulation_v3_pure.py
    ```

## 🎮 Controls / Управление

| Key | Action |
| :--- | :--- |
| **SPACE** | Start / Pause the experiment |
| **R** | Reset statistics and position |
| **L** | Switch Language (RU/EN) |
| **ESC** | Exit |

## 📊 Understanding the Data / Понимание данных

*   **Steps Taken:** Total number of random moves made.
*   **Avg Distance:** Average distance from the target. Lower is better.
*   **Directional Bias:** The most important metric.
    *   `0.0000`: Perfect randomness (no influence).
    *   `> 0.0000`: The agent is statistically drifting towards the target.
    *   `< 0.0000`: The agent is drifting away.

*Note: Due to the Law of Large Numbers, short-term fluctuations are normal. Look for sustained deviations over hundreds of steps.*