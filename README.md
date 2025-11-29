# Habit Tracker

A simple, clean, and minimal habit-tracking web app built with **Flask**, **SQLite**, **Chart.js**, and vanilla **JavaScript**.
Users can create habits, track their daily progress, and visualize activity through an interactive 30-day chart.

## Features
- User authentication (register, login, logout)
- Create, edit, and delete habits
- Mark habits as done/undone with AJAX
- Automatic streak calculation
- 30-day activity chart using Chart.js
- History page for completed actions
- Fully responsive layout

## Technologies
- Python (Flask)
- SQLite
- Jinja2 Templates
- Chart.js
- HTML / CSS / JavaScript

## Setup
1. Clone the project
2. Install dependencies:
pip install -r requirements.txt
3. Run the server:
flask run
4. Open in browser:
http://127.0.0.1:5000

## Database Structure
The project uses a lightweight SQLite database containing three tables:
- `users` — authentication
- `habits` — user habits
- `completions` — daily tracking data

## About the Developer
Created by **Abolfazl Tayebi**
Instagram / GitHub: **SkillfyDev**

This project helped me deepen my understanding of backend logic,
front-end responsiveness,
templating, and database design.
Feel free to explore, improve, or use it for learning.
