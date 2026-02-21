# OpenAI Status Page Tracker 🔍

[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

An efficient, event-based Python application that automatically detects and logs service updates from OpenAI's status page. Built with scalability in mind to handle 100+ similar status pages.

## 📋 Table of Contents
- [Features](#features)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Usage](#usage)
- [Architecture](#architecture)
- [How It Works](#how-it-works)
- [Scaling to 100+ Services](#scaling-to-100-services)
- [Configuration](#configuration)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

## ✨ Features

- 🔄 **Efficient Change Detection**: Uses content hashing to detect changes without parsing entire pages
- 📡 **API-First Approach**: Attempts to fetch data via status page APIs before falling back to HTML parsing
- ⚡ **Asynchronous Design**: Handles multiple trackers efficiently without blocking
- 🎯 **Smart Deduplication**: Prevents reporting duplicate events
- 📊 **Extensible Architecture**: Easy to add trackers for other status pages
- 🔧 **Adaptive Polling**: Adjusts polling frequency based on failure rates
- 🧪 **Demo/Simulation Mode**: Test the system with simulated data
- 🚦 **Graceful Shutdown**: Handles Ctrl+C and system signals properly
- 📝 **Comprehensive Logging**: Debug mode available for troubleshooting

## 🚀 Quick Start

```bash
# Clone the repository
git clone <your-repo-url>
cd openai-status-tracker

# Run the simulation (recommended first)
python consolidated_tracker.py --simulate

# Run the real tracker
python consolidated_tracker.py
Example Output
text
🚀 Starting OpenAI Status Tracker (Real Mode)
⏱️  Polling interval: 30 seconds
🔍 Press Ctrl+C to stop

[2024-01-15 14:32:00] 🔔 OpenAI Status
📌 Product: Chat Completions API
📊 Status: Degraded performance due to upstream issue
--------------------------------------------------------------------------------

[2024-01-15 14:35:12] 🔔 OpenAI Status
📌 Product: Responses API
📊 Status: Minor outage in US-East region
📝 Details: We're investigating increased error rates...
--------------------------------------------------------------------------------
 Architecture
The solution is built with scalability and maintainability in mind:

text
┌─────────────────────────────────────────────────────────┐
│                    StatusTrackerManager                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ OpenAI Tracker│  │   Other API  │  │   More...    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
            ┌───────────────┐    ┌───────────────┐
            │   API Fetch   │    │  HTML Parse   │
            │   (Primary)   │    │  (Fallback)   │
            └───────────────┘    └───────────────┘

Run Unit Tests
bash
python consolidated_tracker.py --test
Manual Testing with Simulation
bash
python consolidated_tracker.py --simulate
The simulation mode generates sample status updates every few seconds to demonstrate functionality without waiting for real OpenAI status changes.
📁 Project Structure
text
openai-status-tracker/
│
├── consolidated_tracker.py    # Main application file
├── README.md                  # This documentation
└── requirements.txt           # Dependencies (optional)



# DEPLOY Link
https://open-ai-beta-mauve.vercel.app/

