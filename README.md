# CPU Scheduling Simulator

A Python-based desktop application that simulates and visualizes different CPU scheduling algorithms through an interactive graphical user interface (GUI).

The application allows users to select a scheduling algorithm, enter process information, execute simulations, and analyze CPU scheduling performance through Gantt Charts, process tables, and average performance metrics.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Technologies Used](#technologies-used)
- [System Requirements](#system-requirements)
- [Installation and Setup](#installation-and-setup)
- [How to Use](#how-to-use)
  - [Step 1: Choose a Scheduling Algorithm](#step-1-choose-a-scheduling-algorithm)
  - [Step 2: Enter Process Information](#step-2-enter-process-information)
  - [Step 3: Run the Simulation](#step-3-run-the-simulation)
  - [Step 4: View Simulation Results](#step-4-view-simulation-results)
- [Scheduling Algorithms](#scheduling-algorithms)
- [Scheduling Formulas](#scheduling-formulas)
- [Starting a New Simulation](#starting-a-new-simulation)
- [Troubleshooting](#troubleshooting)
- [Project Structure](#project-structure)
- [Conclusion](#conclusion)

---

## Overview

The **CPU Scheduling Simulator** demonstrates how different CPU scheduling algorithms manage and execute processes in an operating system.

It provides an interactive environment for understanding process scheduling, CPU execution order, and performance evaluation.

The application follows a four-stage workflow:

1. Algorithm Selection
2. Process Input
3. Simulation Processing
4. Results Visualization

## Features

- **Four CPU Scheduling Algorithms**
  - First Come, First Serve (FCFS)
  - Shortest Job First (SJF)
  - Shortest Remaining Time First (SRTF)
  - Priority Scheduling

- **Process Management**
  - Add processes manually.
  - Automatically generate process IDs (P1, P2, P3, etc.).
  - Load sample process data.
  - Remove the last added process.
  - Clear all processes.

- **Simulation and Visualization**
  - Animated loading screen.
  - Visual Gantt Chart.
  - Process scheduling table.
  - Automatic calculation of Completion Time (CT).
  - Automatic calculation of Turnaround Time (TAT).
  - Automatic calculation of Waiting Time (WT).
  - Automatic calculation of Response Time (RT).

- **Performance Metrics**
  - Average Turnaround Time.
  - Average Waiting Time.
  - Average Response Time.

- **Interactive GUI**
  - Dark-themed interface.
  - Algorithm selection cards.
  - Process input forms.
  - Real-time process queue display.
  - Simulation progress indicator.

---

## Technologies Used

| Technology | Purpose |
|:---|:---|
| Python | Main programming language |
| Tkinter | Graphical User Interface |
| ttk | GUI tables and interface components |
| Dataclasses | Process data representation |
| Time | Simulation loading animation |

---

## System Requirements

Before running the application, ensure that you have the following:

- Python 3.8 or later
- Visual Studio Code or another Python-compatible IDE
- Tkinter (usually included with standard Python installations)

No additional third-party Python packages are required.

---

## Installation and Setup

### 1. Install Python

Download and install Python from the official website:

[https://www.python.org/downloads/](https://www.python.org/downloads/)

For Windows users, make sure to enable **Add Python to PATH** during installation.

### 2. Clone the Repository

Open your terminal and execute:

```bash
git clone <repository-url>
```

Navigate to the project directory:

```bash
cd CPU-Scheduling-Simulator
```

Alternatively, you can download the repository as a ZIP file and extract it.

### 3. Open the Project

Open the project folder in Visual Studio Code.

Make sure the main Python file is named:

```text
cpu_scheduler.py
```

### 4. Run the Application

Open the integrated terminal in Visual Studio Code:

**Terminal → New Terminal**

Execute the following command:

```bash
python cpu_scheduler.py
```

If your system uses the Python launcher, you can also run:

```bash
py cpu_scheduler.py
```

The CPU Scheduling Simulator window should appear.

---

## How to Use

The application follows four main stages.

### Step 1: Choose a Scheduling Algorithm

Upon launching the application, the first screen displays four available scheduling algorithms.

Select your preferred algorithm:

| Algorithm | Scheduling Type | Description |
|:---|:---|:---|
| First Come, First Serve (FCFS) | Non-preemptive | Executes processes in arrival order. |
| Shortest Job First (SJF) | Non-preemptive | Executes the available process with the shortest burst time. |
| Shortest Remaining Time First (SRTF) | Preemptive | Executes the process with the shortest remaining time. |
| Priority | Non-preemptive | Executes the available process with the highest priority. |

Click **Continue** to proceed.

### Step 2: Enter Process Information

The second screen allows you to add processes to the process queue.

Each process contains the following information:

| Input | Description |
|:---|:---|
| Process ID (PID) | Automatically assigned identifier (P1, P2, P3, etc.). |
| Arrival Time (AT) | Time when the process enters the ready queue. |
| Burst Time (BT) | Total CPU execution time required by the process. |
| Priority | Priority assigned to a process. Required only for Priority Scheduling. |

#### Adding a Process

1. Enter the Arrival Time.
2. Enter the Burst Time.
3. If using Priority Scheduling, enter the Priority value.
4. Click **+ Add Process**.
5. Repeat the process to add more processes.

#### Process Management Buttons

| Button | Function |
|:---|:---|
| Add Process | Adds a new process to the queue. |
| Load Sample Data | Automatically loads predefined sample processes. |
| Remove Last | Removes the most recently added process. |
| Clear All | Removes all processes from the queue. |
| Back | Returns to algorithm selection. |
| Run Simulation | Starts the scheduling simulation. |

#### Input Validation Rules

- Arrival Time must be a whole number greater than or equal to `0`.
- Burst Time must be a whole number greater than `0`.
- Priority must be a whole number when using Priority Scheduling.
- At least one process must be added before running the simulation.

**Note:** In Priority Scheduling, a lower numerical value represents a higher priority.

### Step 3: Run the Simulation

After clicking **Run Simulation**, the application displays a loading screen.

During this stage, the program:

1. Reads the process queue.
2. Applies the selected scheduling algorithm.
3. Computes CT, TAT, WT, and RT.
4. Generates the Gantt Chart.

The loading screen includes:

- Animated CPU indicator.
- Progress bar.
- Percentage counter.
- Simulation status messages.

The loading animation lasts approximately 2.6 seconds before displaying the results.

### Step 4: View Simulation Results

After the simulation finishes, the results screen displays three main sections.

#### A. Gantt Chart

The Gantt Chart visually represents the execution order of processes over time.

- Each colored block represents a process.
- Each block displays its corresponding Process ID.
- Numbers below the blocks indicate execution start and end times.
- `Idle` indicates that the CPU has no available process to execute.

#### B. Process Table

The process table displays the calculated scheduling information for every process.

| Column | Description |
|:---|:---|
| PID | Process identifier |
| AT | Arrival Time |
| BT | Burst Time |
| CT | Completion Time |
| TAT | Turnaround Time |
| WT | Waiting Time |
| RT | Response Time |

#### C. Average Performance Metrics

The application automatically calculates and displays:

- Average Turnaround Time
- Average Waiting Time
- Average Response Time

These metrics help evaluate the performance of the selected scheduling algorithm.

---

## Scheduling Algorithms

### 1. First Come, First Serve (FCFS)

FCFS is a **non-preemptive scheduling algorithm** that executes processes in the order they arrive in the ready queue.

Once a process starts executing, it continues until completion.

**Key characteristic:** Processes are served based on arrival order.

### 2. Shortest Job First (SJF)

SJF is a **non-preemptive scheduling algorithm** that selects the available process with the shortest burst time.

The selected process executes until completion before another process is selected.

**Key characteristic:** The process requiring the least CPU execution time is selected first.

### 3. Shortest Remaining Time First (SRTF)

SRTF is the **preemptive version of Shortest Job First**.

The CPU selects the available process with the shortest remaining execution time. If a new process arrives with a shorter remaining time, the currently running process can be interrupted.

**Key characteristic:** Process execution can be interrupted when a shorter remaining-time process becomes available.

### 4. Priority Scheduling

Priority Scheduling is a **non-preemptive scheduling algorithm** that selects the available process with the highest priority.

In this simulator, a lower numerical priority value represents a higher priority.

Once execution begins, the selected process continues until completion.

**Key characteristic:** Processes are selected according to their assigned priority values.

---

## Scheduling Formulas

The simulator uses the following formulas to calculate process performance.

### Completion Time (CT)

The time at which a process finishes execution.

### Turnaround Time (TAT)

The total time a process spends in the system, from arrival until completion.

```text
TAT = CT - AT
```

### Waiting Time (WT)

The total time a process spends waiting in the ready queue.

```text
WT = TAT - BT
```

### Response Time (RT)

The time between a process arriving and receiving CPU execution for the first time.

```text
RT = First Start Time - AT
```

### Average Turnaround Time

```text
Average TAT = Sum of all TAT / Number of Processes
```

### Average Waiting Time

```text
Average WT = Sum of all WT / Number of Processes
```

### Average Response Time

```text
Average RT = Sum of all RT / Number of Processes
```

---

## Starting a New Simulation

After viewing the results, users can choose between two actions.

| Button | Function |
|:---|:---|
| Edit Processes | Returns to the process input screen while retaining the existing process queue. |
| New Simulation | Clears the existing processes and results and returns to algorithm selection. |

You can select another scheduling algorithm and perform a new simulation.

---

## Troubleshooting

### Python is not recognized as a command

**Solution:**
- Check whether Python is installed.
- Ensure Python was added to the system PATH.
- Restart Visual Studio Code and try again.

### Tkinter is not installed

**Solution:**

On Linux, install Tkinter using:

```bash
sudo apt install python3-tk
```

On Windows, use a Python installation that includes the Tcl/Tk and IDLE components.

### Invalid input appears

**Solution:**
- Enter whole numbers only.
- Make sure Arrival Time is not negative.
- Make sure Burst Time is greater than zero.
- Enter a valid whole-number priority when using Priority Scheduling.

### The simulation does not start

**Solution:**
- Make sure at least one process has been added.
- Check that all required process information has been entered correctly.

---

## Project Structure

```text
CPU-Scheduling-Simulator/
│
├── cpu_scheduler.py
│
└── README.md
```

The main Python file contains the scheduling algorithms, process management functions, GUI components, simulation logic, and results visualization.

---

## Conclusion

The **CPU Scheduling Simulator** provides an interactive way to understand and observe how different CPU scheduling algorithms operate.

Through its graphical interface, users can enter processes, execute scheduling simulations, visualize CPU execution using a Gantt Chart, and evaluate scheduling performance through calculated metrics.

This project is designed as an educational tool for learning and demonstrating fundamental Operating System concepts related to CPU scheduling.

---

**Developed using Python and Tkinter.**
