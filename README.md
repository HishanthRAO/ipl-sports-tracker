# IPL Friends League

A Flask-based web application for tracking IPL matches with friends. Predict match winners and compete on the leaderboard - each correct prediction earns **15 points**!

## Features

- **Live IPL Schedule**: View all upcoming and completed matches
- **Prediction System**: Predict match winners before they start
- **Scoring**: Earn 15 points for each correct prediction
- **Leaderboard**: Track your ranking among friends
- **Admin Panel**: Add matches and update results
- **User Authentication**: Register and login to participate

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python app.py
```

### 3. Access the Website

Open your browser and go to: `http://localhost:5000`

## Default Admin Login

- **Username**: `admin`
- **Password**: `admin123`

## How to Use

### For Players:
1. Register an account
2. Login and go to "Predict" page
3. Select winners for upcoming matches
4. Check "Leaderboard" to see your ranking

### For Admin:
1. Login with admin credentials
2. Go to "Admin" → "Manage Matches"
3. Add upcoming matches with team details
4. After match completion, update the result
5. Points are automatically awarded to correct predictors

## Project Structure

```
ipl_website/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── ipl.db             # SQLite database (created on first run)
├── templates/         # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── schedule.html
│   ├── predict.html
│   ├── leaderboard.html
│   └── admin/
│       ├── dashboard.html
│       ├── matches.html
│       └── users.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```

## IPL Teams Supported

- CSK - Chennai Super Kings
- MI - Mumbai Indians
- RCB - Royal Challengers Bangalore
- KKR - Kolkata Knight Riders
- SRH - Sunrisers Hyderabad
- DC - Delhi Capitals
- PBKS - Punjab Kings
- RR - Rajasthan Royals
- LSG - Lucknow Super Giants
- GT - Gujarat Titans

## Technology Stack

- **Backend**: Flask (Python)
- **Database**: SQLite
- **Frontend**: Bootstrap 5, HTML5, CSS3, JavaScript
