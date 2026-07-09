document.addEventListener('DOMContentLoaded', () => {
    const homeSelect   = document.getElementById('home-team');
    const awaySelect   = document.getElementById('away-team');
    const form         = document.getElementById('predict-form');
    const errorAlert   = document.getElementById('error-alert');
    const resultsBlock = document.getElementById('results-section');
    const winnerText   = document.getElementById('winner-text');
    const probFill     = document.getElementById('prob-fill');
    const probText     = document.getElementById('prob-text');
    const homeProbLbl  = document.getElementById('home-prob-label');
    const awayProbLbl  = document.getElementById('away-prob-label');
    const statsContainer = document.getElementById('stats-container');
    const runBtn       = document.getElementById('run-btn');

    const navbar       = document.getElementById('navbar');

    // ── Navbar scroll shrink ──
    window.addEventListener('scroll', () => {
        navbar.classList.toggle('scrolled', window.scrollY > 60);
    });

    // ── IntersectionObserver for all .reveal + .kpi-row ──
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(e => {
            if (e.isIntersecting) {
                e.target.classList.add('in-view');
                // Trigger bars once visible
                if (e.target.classList.contains('kpi-row')) {
                    const away = e.target.querySelector('.kpi-bar-away');
                    const home = e.target.querySelector('.kpi-bar-home');
                    if (away) away.style.width = away.dataset.target;
                    if (home) home.style.width = home.dataset.target;
                }
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.reveal').forEach(el => observer.observe(el));

    // ── Load teams ──
    fetch('/api/teams')
        .then(r => r.json())
        .then(teams => {
            teams.forEach(t => {
                homeSelect.add(new Option(t, t));
                awaySelect.add(new Option(t, t));
            });
        })
        .catch(console.error);

    // ── Form submit ──
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        errorAlert.classList.add('hidden');
        resultsBlock.classList.add('hidden');

        // Reset H2H section
        const h2hSection = document.getElementById('h2h-home-section');
        h2hSection.style.display = 'none';
        document.getElementById('h2h-home-record').style.display = 'none';
        document.getElementById('h2h-home-table-wrap').innerHTML =
            '<div class="h2h-skel"></div><div class="h2h-skel" style="opacity:0.6"></div><div class="h2h-skel" style="opacity:0.3"></div>';

        const home_team = homeSelect.value;
        const away_team = awaySelect.value;

        if (home_team === away_team) {
            errorAlert.textContent = 'Please select two different teams.';
            errorAlert.classList.remove('hidden');
            return;
        }

        runBtn.querySelector('.btn-text').textContent = 'Analyzing...';
        runBtn.style.opacity = '0.7';
        runBtn.style.pointerEvents = 'none';

        try {
            const req = await fetch('/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ home_team, away_team })
            });

            const data = await req.json();
            if (!req.ok) throw new Error(data.error || 'Prediction failed');

            // ── Populate winners ──
            winnerText.textContent = data.prediction === 'HOME WIN' ? home_team : away_team;

            const hProb = (data.prob_home_win * 100).toFixed(1);
            const aProb = (100 - data.prob_home_win * 100).toFixed(1);

            homeProbLbl.textContent = `${home_team} ${hProb}%`;
            awayProbLbl.textContent = `${away_team} ${aProb}%`;
            probText.textContent    = data.prediction === 'HOME WIN' ? `${hProb}%` : `${aProb}%`;

            // Fill probability track with home win probability
            setTimeout(() => { probFill.style.width = `${hProb}%`; }, 100);

            // ── Build KPI rows ──
            statsContainer.innerHTML = '';

            const metrics = [
                ['PTS_ROLL',         'Points'],
                ['AST_ROLL',         'Assists'],
                ['REB_ROLL',         'Rebounds'],
                ['FG_PCT_ROLL',      'FG %'],
                ['OFF_RATING_ROLL',  'Off. Rating'],
                ['DEF_RATING_ROLL',  'Def. Rating'],
                ['PLUS_MINUS_ROLL',  '+/−'],
                ['AST_TO_ROLL',      'AST / TO'],
            ];

            metrics.forEach(([key, label], i) => {
                const h = typeof data.home_stats[key] === 'number' ? data.home_stats[key] : 0;
                const a = typeof data.away_stats[key] === 'number' ? data.away_stats[key] : 0;

                const total = Math.abs(h) + Math.abs(a);
                const hPct  = total === 0 ? 50 : Math.round(Math.abs(h) / total * 100);
                const aPct  = 100 - hPct;

                let hClass = 'kpi-worse';
                let aClass = 'kpi-worse';
                if (h === a) {
                    hClass = 'kpi-tie'; aClass = 'kpi-tie';
                } else if (key === 'DEF_RATING_ROLL') { // For defensive rating, lower is better
                    hClass = h < a ? 'kpi-better' : 'kpi-worse';
                    aClass = a < h ? 'kpi-better' : 'kpi-worse';
                } else {
                    hClass = h > a ? 'kpi-better' : 'kpi-worse';
                    aClass = a > h ? 'kpi-better' : 'kpi-worse';
                }

                const fmt = (v, k) => k.includes('PCT') ? `${(v * 100).toFixed(1)}%` : v.toFixed(1);

                const row = document.createElement('div');
                row.className = 'kpi-row';
                row.style.transitionDelay = `${i * 0.07}s`;
                row.innerHTML = `
                    <div class="kpi-val left ${aClass}">${fmt(a, key)}</div>
                    <div class="kpi-label">${label}</div>
                    <div class="kpi-val right ${hClass}">${fmt(h, key)}</div>
                    <div style="grid-column:1/-1">
                        <div class="kpi-bar-wrap">
                            <div class="kpi-bar-away" data-target="${aPct}%" style="width:0%"></div>
                            <div class="kpi-bar-home" data-target="${hPct}%" style="width:0%"></div>
                        </div>
                    </div>
                `;
                statsContainer.appendChild(row);
                observer.observe(row); // trigger bars on scroll-into-view
            });

            // ── Show section & scroll ──
            resultsBlock.classList.remove('hidden');

            // Observe new .reveal children under results
            resultsBlock.querySelectorAll('.reveal').forEach(el => observer.observe(el));

            setTimeout(() => {
                resultsBlock.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }, 200);

            // ── Fetch H2H history ──
            h2hSection.style.display = 'block';
            observer.observe(h2hSection);
            fetchH2H(away_team, home_team);

        } catch (err) {
            errorAlert.textContent = err.message;
            errorAlert.classList.remove('hidden');
        } finally {
            runBtn.querySelector('.btn-text').textContent = 'Analyze Matchup';
            runBtn.style.opacity = '1';
            runBtn.style.pointerEvents = 'auto';
        }
    });

    // ── H2H fetch & render ──
    function fetchH2H(awayTeam, homeTeam) {
        fetch(`/api/h2h/${encodeURIComponent(awayTeam)}/${encodeURIComponent(homeTeam)}`)
            .then(r => r.json())
            .then(data => renderH2H(data, awayTeam, homeTeam))
            .catch(() => {
                document.getElementById('h2h-home-table-wrap').innerHTML =
                    '<div class="h2h-empty">Could not load head-to-head history.</div>';
            });
    }

    function renderH2H(data, awayTeam, homeTeam) {
        const wrap = document.getElementById('h2h-home-table-wrap');

        if (!data.games || data.games.length === 0) {
            wrap.innerHTML = '<div class="h2h-empty">No head-to-head games found in the past 5 seasons.</div>';
            return;
        }

        // Compute record from awayTeam's perspective (team1)
        let t1Wins = 0, t2Wins = 0;
        data.games.forEach(g => {
            if (g.winner === awayTeam) t1Wins++;
            else if (g.winner === homeTeam) t2Wins++;
        });

        const t1Num = document.getElementById('h2h-t1-wins');
        const t2Num = document.getElementById('h2h-t2-wins');
        
        t1Num.textContent = t1Wins;
        t2Num.textContent = t2Wins;
        document.getElementById('h2h-t1-lbl').textContent  = `${awayTeam} Wins`;
        document.getElementById('h2h-t2-lbl').textContent  = `${homeTeam} Wins`;
        
        // Apply glowing effect (accent) only to the winner
        if (t1Wins > t2Wins) {
            t1Num.className = 'h2h-rec-num accent';
            t2Num.className = 'h2h-rec-num dim';
        } else if (t2Wins > t1Wins) {
            t1Num.className = 'h2h-rec-num dim';
            t2Num.className = 'h2h-rec-num accent';
        } else {
            t1Num.className = 'h2h-rec-num dim';
            t2Num.className = 'h2h-rec-num dim';
        }
        document.getElementById('h2h-home-record').style.display = 'flex';

        // Group games by season
        const bySeason = {};
        data.games.forEach(g => {
            (bySeason[g.season] = bySeason[g.season] || []).push(g);
        });

        // Stat labels for the detail panel
        const STAT_LABELS = {
            'FG': 'FG', 'FGA': 'FGA', 'FG%': 'FG%',
            '3P': '3PT', '3PA': '3PA', '3P%': '3P%',
            'FT': 'FT', 'FTA': 'FTA', 'FT%': 'FT%',
            'ORB': 'OREB', 'DRB': 'DREB', 'TRB': 'REB',
            'AST': 'AST', 'STL': 'STL', 'BLK': 'BLK',
            'TOV': 'TOV', 'PF': 'PF'
        };

        let html = '';
        for (const [season, games] of Object.entries(bySeason)) {
            html += `<div class="h2h-season-hdr">${season}</div>`;
            games.forEach((g, gi) => {
                const t1Won = g.winner === awayTeam;
                const awayWon = g.winner === g.away;
                const homeWon = g.winner === g.home;

                const awayScoreHtml = awayWon
                    ? `<span class="w-pts">${g.away_score ?? '—'}</span>`
                    : `<span class="l-pts">${g.away_score ?? '—'}</span>`;
                const homeScoreHtml = homeWon
                    ? `<span class="w-pts">${g.home_score ?? '—'}</span>`
                    : `<span class="l-pts">${g.home_score ?? '—'}</span>`;

                const badgeClass = 'w';
                const badgeText = t1Won ? `${awayTeam} W` : `${homeTeam} W`;

                // Detail panel stats
                const t1_stats = g.t1_stats || {};
                const t2_stats = g.t2_stats || {};
                let statsHtml = '';
                
                const buildStatCards = (stats) => {
                    if (!stats || Object.keys(stats).length === 0) return '';
                    return Object.entries(STAT_LABELS).map(([key, lbl]) => {
                        const val = stats[key];
                        if (val === undefined || val === null) return '';
                        const display = key.includes('%') ? (val * 100).toFixed(1) + '%' : Math.round(val);
                        return `<div class="h2h-stat-card">
                            <div class="h2h-stat-val">${display}</div>
                            <div class="h2h-stat-lbl">${lbl}</div>
                        </div>`;
                    }).filter(Boolean).join('');
                };

                const statCardsT1 = buildStatCards(t1_stats);
                const statCardsT2 = buildStatCards(t2_stats);

                if (statCardsT1 || statCardsT2) {
                    statsHtml = `<div class="h2h-detail-inner h2h-detail-teams">`;
                    if (statCardsT1) {
                        statsHtml += `
                            <div>
                                <div class="h2h-team-col-header">${awayTeam} Box Score</div>
                                <div class="h2h-stats-grid">${statCardsT1}</div>
                            </div>`;
                    }
                    if (statCardsT2) {
                        statsHtml += `
                            <div>
                                <div class="h2h-team-col-header">${homeTeam} Box Score</div>
                                <div class="h2h-stats-grid">${statCardsT2}</div>
                            </div>`;
                    }
                    statsHtml += `</div>`;
                }

                html += `
                <div class="h2h-game-row" id="h2h-row-${season}-${gi}">
                    <div class="h2h-game-summary" onclick="this.parentElement.classList.toggle('open')">
                        <div class="h2h-date">${g.date}</div>
                        <div class="h2h-matchup">${g.away} @ ${g.home}</div>
                        <div class="h2h-score-cell">${awayScoreHtml} – ${homeScoreHtml}</div>
                        <div style="display:flex;align-items:center;gap:0.6rem;">
                            <span class="h2h-result-badge ${badgeClass}">${badgeText}</span>
                            <span class="h2h-chevron">▶</span>
                        </div>
                    </div>
                    <div class="h2h-detail">${statsHtml}</div>
                </div>`;
            });
        }

        wrap.innerHTML = html;
        // Observe new reveal elements
        wrap.querySelectorAll('.reveal').forEach(el => observer.observe(el));
    }
});
