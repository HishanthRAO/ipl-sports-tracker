// IPL Friends League - Frontend JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Auto-refresh live matches every 30 seconds
    if (document.querySelector('.match-live')) {
        setInterval(function() {
            refreshLiveMatches();
        }, 30000);
    }

    // Countdown timers for upcoming matches
    initCountdownTimers();

    // Highlight current user's row in leaderboard
    highlightCurrentUser();
});

// Refresh live match data
function refreshLiveMatches() {
    fetch('/api/matches')
        .then(response => response.json())
        .then(data => {
            // Update the DOM with new match data
            data.forEach(match => {
                const matchElement = document.querySelector(`[data-match-id="${match.id}"]`);
                if (matchElement && match.status === 'live') {
                    // Update scores if match is live
                    const team1Score = matchElement.querySelector('.team1-score');
                    const team2Score = matchElement.querySelector('.team2-score');
                    if (team1Score) team1Score.textContent = match.team1_score || '-';
                    if (team2Score) team2Score.textContent = match.team2_score || '-';
                }
            });
        })
        .catch(error => console.error('Error fetching matches:', error));
}

// Initialize countdown timers for upcoming matches
function initCountdownTimers() {
    const countdownElements = document.querySelectorAll('.countdown');

    countdownElements.forEach(element => {
        const matchTime = new Date(element.dataset.matchTime).getTime();

        function updateCountdown() {
            const now = new Date().getTime();
            const distance = matchTime - now;

            if (distance < 0) {
                element.innerHTML = 'Match Started!';
                return;
            }

            const days = Math.floor(distance / (1000 * 60 * 60 * 24));
            const hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
            const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));

            element.innerHTML = `${days}d ${hours}h ${minutes}m`;
        }

        updateCountdown();
        setInterval(updateCountdown, 60000);
    });
}

// Highlight current user in leaderboard
function highlightCurrentUser() {
    const currentUser = document.querySelector('meta[name="current-user"]')?.content;
    if (currentUser) {
        const rows = document.querySelectorAll('table tbody tr');
        rows.forEach(row => {
            const usernameCell = row.querySelector('td:nth-child(2)');
            if (usernameCell && usernameCell.textContent.trim() === currentUser) {
                row.classList.add('table-primary');
            }
        });
    }
}

// Form validation
function validatePredictionForm(form) {
    const selected = form.querySelector('input[name="predicted_winner"]:checked');
    if (!selected) {
        alert('Please select a team to predict!');
        return false;
    }
    return true;
}

// Confirm actions
function confirmAction(message) {
    return confirm(message);
}

// Toast notifications
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) return;

    const toast = document.createElement('div');
    toast.className = `alert alert-${type} alert-dismissible fade show`;
    toast.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// API Helper
const API = {
    async getLeaderboard() {
        try {
            const response = await fetch('/api/leaderboard');
            return await response.json();
        } catch (error) {
            console.error('Error fetching leaderboard:', error);
            return [];
        }
    },

    async getMatches() {
        try {
            const response = await fetch('/api/matches');
            return await response.json();
        } catch (error) {
            console.error('Error fetching matches:', error);
            return [];
        }
    }
};

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { API, showToast, confirmAction };
}
