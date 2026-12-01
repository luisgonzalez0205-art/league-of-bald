<script>
	// Weekly VP standings breakdown, used on the home page and /weekly-standings.
	//   <WeeklyStandings />                   full page version
	//   <WeeklyStandings title="Standings" /> adds a heading (home page)
	// Data is rebuilt weekly by the "Update Sleeper standings" GitHub Action (weekly.py).
	import { onMount } from 'svelte';

	export let title = '';

	const SOURCE =
		'https://raw.githubusercontent.com/luisgonzalez0205-art/league-of-bald/master/static/weekly-standings.json';

	let data = null;
	let error = null;
	let selected = null; // week number being shown
	let gridMode = 'vp'; // 'vp' | 'total' | 'place'

	onMount(async () => {
		try {
			const res = await fetch(SOURCE, { cache: 'no-store' });
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			data = await res.json();
			selected = data.weeks[data.weeks.length - 1] ?? null;
		} catch (e) {
			error = e.message;
		}
	});

	const fmt = (n) => (Number.isInteger(n) ? String(n) : n.toFixed(1));
	const pts = (n) => (n == null ? '–' : Number(n).toFixed(2));
	const rec = (r) => `${r.w}-${r.l}${r.t ? `-${r.t}` : ''}`;
	const ordinal = (n) => {
		const s = ['th', 'st', 'nd', 'rd'];
		const v = n % 100;
		return n + (s[(v - 20) % 10] || s[v] || s[0]);
	};

	$: teamById = data ? Object.fromEntries(data.teams.map((t) => [t.roster_id, t])) : {};
	$: weekIdx = data ? data.weeks.indexOf(selected) : -1;
	$: week = data && weekIdx >= 0 ? data.weekly[weekIdx] : null;
	$: maxVp = data
		? data.scoring.h2h_win + (data.teams.length - 2) * data.scoring.non_opponent_win
		: 16;
	$: topRow = week?.rows[0];
	$: highRow = week ? week.rows.reduce((a, b) => (b.points > a.points ? b : a)) : null;
	$: mover = week
		? week.rows.reduce((a, b) => (b.place_change > a.place_change ? b : a))
		: null;

	// Lookup: cells[roster_id][week] -> row
	$: cells = data
		? data.weekly.reduce((acc, w) => {
				for (const r of w.rows) (acc[r.roster_id] ||= {})[w.week] = r;
				return acc;
		  }, {})
		: {};
	$: lastWeekNo = data?.weeks[data.weeks.length - 1];

	const go = (step) => {
		const i = weekIdx + step;
		if (i >= 0 && i < data.weeks.length) selected = data.weeks[i];
	};

	// Green for big VP weeks, red for small ones
	const shade = (vp, max) => {
		if (vp == null || !max) return 'transparent';
		const pct = vp / max;
		const color = pct >= 0.5 ? '46, 160, 67' : '218, 54, 51';
		const strength = Math.abs(pct - 0.5) * 2 * 0.5;
		return `rgba(${color}, ${strength.toFixed(2)})`;
	};
	const cellText = (r, mode) =>
		!r ? '' : mode === 'vp' ? fmt(r.vp) : mode === 'total' ? fmt(r.total_vp) : r.place;
	const cellBg = (r, mode, max, n) =>
		!r
			? 'transparent'
			: mode === 'vp'
			? shade(r.vp, max)
			: mode === 'place'
			? shade(n - r.place, n - 1)
			: 'transparent';
</script>

<section class="weekly">
	{#if title}<h2 class="title">{title}</h2>{/if}

	{#if error}
		<p class="note">
			This page couldn't load ({error}). Run the "Update Sleeper standings" workflow on GitHub to
			create it.
		</p>
	{:else if !data}
		<p class="note">Loading…</p>
	{:else if !data.weeks.length}
		<p class="note">No completed weeks yet.</p>
	{:else}
		<p class="note">
			Where every team's VP came from, week by week: {fmt(data.scoring.h2h_win)} VP for a head-to-head
			win, plus {fmt(data.scoring.non_opponent_win)} VP for each other team outscored (up to {fmt(
				maxVp
			)} a week).
		</p>

		<div class="weeks" role="group" aria-label="Choose a week">
			<button class="arrow" on:click={() => go(-1)} disabled={weekIdx <= 0} aria-label="Previous week"
				>‹</button
			>
			<div class="week-list">
				{#each data.weeks as w}
					<button class:active={w === selected} on:click={() => (selected = w)}>{w}</button>
				{/each}
			</div>
			<button
				class="arrow"
				on:click={() => go(1)}
				disabled={weekIdx >= data.weeks.length - 1}
				aria-label="Next week">›</button
			>
		</div>

		{#if week}
			<h2>Week {week.week}</h2>

			<div class="cards">
				<div class="card">
					<div class="label">Most VP</div>
					<div class="value">{teamById[topRow.roster_id]?.team}</div>
					<div class="sub">{fmt(topRow.vp)} VP · {pts(topRow.points)} pts</div>
				</div>
				<div class="card">
					<div class="label">High score</div>
					<div class="value">{teamById[highRow.roster_id]?.team}</div>
					<div class="sub">{pts(highRow.points)} pts</div>
				</div>
				<div class="card">
					<div class="label">Median score</div>
					<div class="value">{pts(week.median)}</div>
					<div class="sub">league-wide</div>
				</div>
				{#if mover && mover.place_change > 0}
					<div class="card">
						<div class="label">Biggest climb</div>
						<div class="value">{teamById[mover.roster_id]?.team}</div>
						<div class="sub">up {mover.place_change} to {ordinal(mover.place)}</div>
					</div>
				{/if}
			</div>

			<div class="table-wrap">
				<table>
					<thead>
						<tr>
							<th class="left">Team</th>
							<th>Score</th>
							<th class="left">Matchup</th>
							<th title="VP from the head-to-head result">H2H VP</th>
							<th title="Other teams outscored this week (not counting the opponent)">Outscored</th>
							<th title="VP from outscoring non-opponents">Field VP</th>
							<th>Week VP</th>
							<th>Season VP</th>
							<th>Standing</th>
						</tr>
					</thead>
					<tbody>
						{#each week.rows as r (r.roster_id)}
							{@const t = teamById[r.roster_id]}
							{@const o = teamById[r.opponent]}
							<tr>
								<td class="left">
									<div class="team">
										{#if t?.avatar}
											<img src={t.avatar} alt="" width="28" height="28" loading="lazy" />
										{:else}
											<span class="avatar-blank" aria-hidden="true">{t?.team.charAt(0)}</span>
										{/if}
										<span class="team-name">{t?.team}</span>
									</div>
								</td>
								<td>
									{pts(r.points)}
									<div class="tiny">{ordinal(r.score_rank)}</div>
								</td>
								<td class="left">
									{#if r.result}
										<span class="badge {r.result}">{r.result}</span>
										<span class="vs">vs {o?.team}</span>
										<div class="tiny">{pts(r.points)} – {pts(r.opp_points)}</div>
									{:else}
										<span class="tiny">No matchup</span>
									{/if}
								</td>
								<td>{fmt(r.h2h_vp)}</td>
								<td>
									{r.non_opp.w + r.non_opp.t * 0.5}
									<span class="tiny">of {r.non_opp.w + r.non_opp.l + r.non_opp.t}</span>
								</td>
								<td>{fmt(r.non_opp_vp)}{#if r.bonus_vp}<div class="tiny">+{fmt(r.bonus_vp)} bonus</div>{/if}</td>
								<td class="vp" style="background: {shade(r.vp, maxVp)}">{fmt(r.vp)}</td>
								<td class="strong">{fmt(r.total_vp)}</td>
								<td>
									{ordinal(r.place)}
									{#if r.place_change > 0}
										<span class="move up" title="Up {r.place_change}">▲{r.place_change}</span>
									{:else if r.place_change < 0}
										<span class="move down" title="Down {-r.place_change}">▼{-r.place_change}</span>
									{/if}
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
			<p class="hint">Sorted by VP earned this week. Standing is the overall table after week {week.week}.</p>
		{/if}

		<h2>Season at a glance</h2>
		<div class="modes" role="group" aria-label="Grid shows">
			<button class:active={gridMode === 'vp'} on:click={() => (gridMode = 'vp')}>VP each week</button>
			<button class:active={gridMode === 'total'} on:click={() => (gridMode = 'total')}
				>Running total</button
			>
			<button class:active={gridMode === 'place'} on:click={() => (gridMode = 'place')}
				>Standing</button
			>
		</div>
		<div class="table-wrap">
			<table class="grid">
				<thead>
					<tr>
						<th class="left sticky">Team</th>
						{#each data.weeks as w}
							<th class="wk" class:sel={w === selected}>
								<button on:click={() => (selected = w)} title="Show week {w}">{w}</button>
							</th>
						{/each}
						<th>Total</th>
					</tr>
				</thead>
				<tbody>
					{#each data.teams as t (t.roster_id)}
						<tr>
							<td class="left sticky team-name">{t.team}</td>
							{#each data.weeks as w}
								{@const r = cells[t.roster_id]?.[w]}
								<td
									class:sel={w === selected}
									style="background: {cellBg(r, gridMode, maxVp, data.teams.length)}"
									title={r ? `Week ${w}: ${pts(r.points)} pts, ${r.result ?? '–'}, ${fmt(r.vp)} VP` : ''}
								>
									{cellText(r, gridMode)}
								</td>
							{/each}
							<td class="strong">{fmt(cells[t.roster_id]?.[lastWeekNo]?.total_vp ?? 0)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="hint">Click a week number to see that week's breakdown above.</p>
		<p class="updated">Updated {data.updated}</p>
	{/if}
</section>

<style>
	.weekly {
		max-width: 1100px;
		margin: 0 auto;
		padding: 1.5rem 1rem 3rem;
	}
	h2 {
		text-align: center;
	}
	.title {
		margin-top: 0;
	}
	h2 {
		margin-top: 2rem;
		margin-bottom: 0.75rem;
	}
	.note {
		text-align: center;
		max-width: 62ch;
		margin: 0 auto 1rem;
		opacity: 0.8;
	}
	.hint,
	.updated {
		text-align: center;
		font-size: 0.8rem;
		opacity: 0.65;
		margin: 0.5rem auto 0.75rem;
	}
	button {
		font: inherit;
		color: inherit;
		cursor: pointer;
	}

	/* Week picker */
	.weeks {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.4rem;
		margin: 1rem auto 0;
	}
	.week-list {
		display: flex;
		gap: 0.3rem;
		overflow-x: auto;
		padding: 0.2rem;
	}
	.week-list button,
	.arrow,
	.modes button {
		border: 1px solid color-mix(in srgb, currentColor 25%, transparent);
		background: transparent;
		border-radius: 999px;
		min-width: 2.2rem;
		height: 2.2rem;
		padding: 0 0.6rem;
		font-variant-numeric: tabular-nums;
	}
	.arrow {
		font-size: 1.3rem;
		line-height: 1;
	}
	.arrow:disabled {
		opacity: 0.3;
		cursor: default;
	}
	.week-list button.active,
	.modes button.active {
		background: #00316b;
		border-color: #00316b;
		color: #fff;
	}

	/* Summary cards */
	.cards {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
		gap: 0.75rem;
		margin: 0 0 1.25rem;
	}
	.card {
		border: 1px solid color-mix(in srgb, currentColor 15%, transparent);
		border-radius: 10px;
		padding: 0.7rem 0.9rem;
		text-align: center;
	}
	.label {
		font-size: 0.75rem;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		opacity: 0.6;
	}
	.value {
		font-weight: 700;
		margin: 0.15rem 0;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.sub {
		font-size: 0.85rem;
		opacity: 0.75;
	}

	/* Tables */
	.table-wrap {
		overflow-x: auto;
	}
	table {
		width: 100%;
		border-collapse: collapse;
		font-variant-numeric: tabular-nums;
	}
	th,
	td {
		padding: 0.5rem 0.45rem;
		text-align: center;
		white-space: nowrap;
		border-bottom: 1px solid color-mix(in srgb, currentColor 15%, transparent);
	}
	th {
		font-size: 0.82rem;
		font-weight: 600;
		opacity: 0.75;
		border-bottom-width: 2px;
	}
	.left {
		text-align: left;
	}
	.team {
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}
	.team img,
	.avatar-blank {
		width: 28px;
		height: 28px;
		border-radius: 50%;
		flex-shrink: 0;
		object-fit: cover;
	}
	.avatar-blank {
		display: grid;
		place-items: center;
		font-weight: 700;
		font-size: 0.8rem;
		background: color-mix(in srgb, currentColor 12%, transparent);
	}
	.team-name {
		font-weight: 600;
	}
	.tiny {
		font-size: 0.72rem;
		opacity: 0.6;
	}
	.vs {
		font-size: 0.85rem;
	}
	.badge {
		display: inline-block;
		width: 1.4rem;
		text-align: center;
		border-radius: 4px;
		font-size: 0.75rem;
		font-weight: 700;
		color: #fff;
		margin-right: 0.25rem;
	}
	.badge.W {
		background: rgb(46, 160, 67);
	}
	.badge.L {
		background: rgb(218, 54, 51);
	}
	.badge.T {
		background: #888;
	}
	.vp,
	.strong {
		font-weight: 700;
	}
	.move {
		font-size: 0.75rem;
		font-weight: 600;
		margin-left: 0.2rem;
	}
	.up {
		color: rgb(46, 160, 67);
	}
	.down {
		color: rgb(218, 54, 51);
	}

	/* Season grid */
	.modes {
		display: flex;
		justify-content: center;
		gap: 0.4rem;
		margin-bottom: 0.75rem;
		flex-wrap: wrap;
	}
	.grid td {
		font-size: 0.85rem;
	}
	.grid .wk button {
		border: none;
		background: none;
		padding: 0.1rem 0.4rem;
		font-weight: 600;
		text-decoration: underline dotted;
	}
	.grid td.sel {
		box-shadow: inset 2px 0 0 currentColor, inset -2px 0 0 currentColor;
	}
	.grid th.sel {
		opacity: 1;
	}
	.sticky {
		position: sticky;
		left: 0;
		background: var(--fff, Canvas);
		z-index: 1;
	}

	@media (max-width: 600px) {
		th,
		td {
			padding: 0.4rem 0.3rem;
			font-size: 0.8rem;
		}
		.team img,
		.avatar-blank {
			display: none;
		}
	}
</style>
