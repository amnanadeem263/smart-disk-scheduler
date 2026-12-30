# Smart Disk Scheduler

### Adaptive Workload-Aware Disk Scheduling Using LOOK and C-LOOK Algorithms

## Overview

Smart Disk Scheduler is a Python-based web application that simulates and compares the LOOK and C-LOOK disk scheduling algorithms.

It allows users to enter disk requests, generate different workloads, analyze performance metrics, and visualize disk-head movement through interactive graphs and step-by-step animation.

The application also includes an **Adaptive Scheduling Mode** that evaluates recent requests and selects the algorithm with the lower performance score.

**Live Demo:** [Open Smart Disk Scheduler](https://smart-disk-scheduler-keurzquwfgnmsjkt9jpauf.streamlit.app/)

## Problem Statement

In HDD-based storage systems, multiple I/O requests can lead to unnecessary disk-head movement and increased waiting times.

LOOK and C-LOOK handle requests differently, and their performance varies depending on workload characteristics. A single fixed algorithm may not provide the best performance in every situation.

This project provides a simulator to compare both algorithms and an adaptive mechanism to select an algorithm based on recent workload performance.

## Features

- **LOOK Algorithm:** Serves requests in both directions, reversing at the last pending request.
- **C-LOOK Algorithm:** Serves requests in one direction with a circular jump.
- **Manual Input:** Enter disk requests, head position, disk size, and direction.
- **Workload Generation:** Generate random, clustered, and edge-heavy workloads.
- **Adaptive Scheduling:** Selects an algorithm using recent performance evaluation.
- **Performance Metrics:** Calculates total seek distance, average waiting time, maximum waiting time, and waiting-time standard deviation.
- **Graph Visualization:** Displays disk-head movement and algorithm comparisons.
- **Step-by-Step Animation:** Visualizes request processing and highlights the C-LOOK circular jump.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming |
| Streamlit | Web application interface |
| Matplotlib | Graph visualization |
| NumPy | Numerical calculations |
| Pandas | Data handling |
| Git & GitHub | Version control |
| Streamlit Cloud | Deployment |

## How Adaptive Scheduling Works

The adaptive mode evaluates recent requests using both LOOK and C-LOOK and calculates a weighted performance score.

\[
Score=(1-w)\frac{Seek}{MaxSeek}
+w\frac{Std}{MaxStd}
\]

Where:

- `w` = Fairness importance weight.
- `Seek` = Total head movement.
- `Std` = Standard deviation of waiting times.

The algorithm with the lower score is selected. The mechanism uses previously arrived requests rather than future requests, and does not guarantee that adaptive mode will always outperform either algorithm.

## Sample Experiment

**Input:**

```text
Request Queue: 98, 183, 37, 122, 14, 124, 65, 67
Initial Head: 53
Direction: Up
Maximum Cylinder: 199
```

**Results:**

| Algorithm | Total Seek Distance |
|---|---:|
| LOOK | 299 cylinders |
| C-LOOK | 322 cylinders |

In this example, LOOK performs better because it requires less total head movement.

## Project Structure

```text
smart-disk-scheduler/
│
├── app.py
├── scheduler.py
├── requirements.txt
├── test_scheduler.py
├── run.sh
├── README.md
└── .gitignore
```

## Installation and Execution

**1. Clone the repository**

```bash
git clone https://github.com/amnanadeem263/smart-disk-scheduler.git
```

**2. Navigate to the project directory**

```bash
cd smart-disk-scheduler
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Run the application**

```bash
streamlit run app.py
```

**5. Open in your browser**

```text
http://localhost:8501
```

## Deployment

The application is deployed using Streamlit Community Cloud and hosted through GitHub.

**Live Application:** [Smart Disk Scheduler](https://smart-disk-scheduler-keurzquwfgnmsjkt9jpauf.streamlit.app/)

## Limitations

- Focuses on HDD disk-head movement.
- Does not include rotational latency or data transfer time.
- Does not control physical disk hardware.
- Adaptive performance depends on workload characteristics.

## Conclusion

Smart Disk Scheduler provides an interactive platform for understanding, comparing, and evaluating LOOK and C-LOOK disk scheduling algorithms. Through workload generation, performance metrics, adaptive selection, and graphical animation, it demonstrates how different scheduling strategies behave under different workloads.

---

*Simulating, Comparing and Understanding Disk Scheduling Algorithms.*
