<script>
	// Playoff picture for the home page: who has clinched, who is out, and the VP each
	// team still needs. Standings come from weekly-standings.json (same file as the
	// Standings table); playoff spots and remaining matchups come from Sleeper.
	import { onMount } from 'svelte';
	import { leagueID } from '$lib/utils/leagueInfo';
	import { playoffPicture } from '$lib/utils/playoffMath';

	const SOURCE =
		'https://raw.githubusercontent.com/luisgonzalez0205-art/league-of-bald/master/static/weekly-standings.json';
	const SLEEPER = `https://api.sleeper.app/v1/league/${leagueID}`;

	let view = null;
	let error = null;
	let hidden = false;

	const getJson = async (url) => {
		const res = await fetch(url, { cache: 'no-store' });
		if (!res.ok) throw new Error(`HTTP ${res.status}`);
		return res.json();
	};

	// Matchups for a future week as pairs of team indexes (null if Sleeper has none yet)
	const getPairs = async (week, index) => {
		try {
			const groups = {};
			for (const m of await getJson(`${SLEEPER}/matchups/${week}`))
				if (m.matchup_id != null) (groups[m.matchup_id] ||= []).push(index[m.roster_id]);
			const pairs = Object.values(groups).filter((g) => g.length === 2);
			return pairs.length * 2 === Object.keys(index).length ? pairs : null;
		} catch {
			return null;
		}
	};

	onMount(async () => {
		try {
			const [data, league] = await Promise.all([getJson(SOURCE), getJson(SLEEPER)]);
			if (!data.weeks.length || String(data.season) !== String(league.season)) {
				hidden = true;
				return;
			}
			const spots = league.settings.playoff_teams;
			const byes = 2 ** Math.ceil(Math.log2(spots)) - spots;
			const through = data.weeks[data.weeks.length - 1];
			const weeksLeft = [];
			for (let w = through + 1; w < league.settings.playoff_week_start; w++) weeksLeft.push(w);

			const teams = data.teams; // already in standings order, tiebreakers applied
			const index = Object.fromEntries(teams.map((t, i) => [t.roster_id, i]));
			const totals = Object.fromEntries(
				data.weekly[data.weekly.length - 1].rows.map((r) => [r.roster_id, r.total_vp])
			);
			const vp = teams.map((t) => totals[t.roster_id] ?? 0);
			const schedule = await Promise.all(weeksLeft.map((w) => getPairs(w, index)));

			const solve = (places) =>
				weeksLeft.length
					? playoffPicture({
							vp,
							schedule,
							spots: places,
							h2h: data.scoring.h2h_win,
							field: data.scoring.non_opponent_win
					  })
					: teams.map((_, i) => ({ clinched: i < places, out: i >= places }));
			const spot = solve(spots);
			const bye = byes ? solve(byes) : null;

			const rows = teams.map((t, i) => ({
				...t,
				seed: i + 1,
				vp: vp[i],
				spot: spot[i],
				bye: bye?.[i],
				opponents: schedule.map((pairs) => {
					const pair = pairs?.find((p) => p.includes(i));
					return pair ? teams[pair[0] === i ? pair[1] : pair[0]].team : 'TBD';
				})
			}));
			view = { rows, spots, byes, through, weeksLeft, max: spot[0].max };
		} catch (e) {
			error = e.message;
		}
	});

	const fmt = (n) => (Number.isInteger(n) ? String(n) : n.toFixed(1));
	const need = (s) =>
		s.clinched ? '✓' : s.out ? '–' : s.toClinch == null ? 'Needs help' : `${fmt(s.toClinch)} VP`;
	const status = (r) =>
		r.bye?.clinched
			? ['in', 'Clinched bye']
			: r.spot.clinched
			? ['in', 'Clinched']
			: r.spot.out
			? ['out', 'Out']
			: ['alive', 'Alive'];

	$: groups = view
		? [
				['in', 'Clinched', view.rows.filter((r) => r.spot.clinched)],
				['alive', 'Still alive', view.rows.filter((r) => !r.spot.clinched && !r.spot.out)],
				['out', 'Out', view.rows.filter((r) => r.spot.out)]
		  ].filter(([, , list]) => list.length)
		: [];
</script>

{#if !hidden}
	<section class="playoffs">
		<h2>Playoff Picture</h2>
		{#if error}
			<p class="note">The playoff picture couldn't load ({error}).</p>
		{:else if !view}
			<p class="note">Loading…</p>
		{:else}
			<p class="note">
				Top {view.spots} make it{view.byes ? `, top ${view.byes} get a bye` : ''}. Through week {view.through}.
				{#if view.weeksLeft.length}
					{view.weeksLeft.length}
					{view.weeksLeft.length === 1 ? 'week' : 'weeks'} left, up to {fmt(view.max)} VP still available
					per team.
				{:else}
					The regular season is final.
				{/if}
			</p>

			<div class="cards">
				{#each groups as [kind, label, list]}
					<div class="card {kind}">
						<div class="label">{label} ({list.length})</div>
						{#each list as r (r.roster_id)}
							<div class="name">{r.team}</div>
						{/each}
					</div>
				{/each}
			</div>

			<div class="table-wrap">
				<table>
					<thead>
						<tr>
							<th>#</th>
							<th class="left">Team</th>
							<th>VP</th>
							<th>Status</th>
							{#if view.weeksLeft.length}
								<th>To clinch</th>
								{#if view.byes}<th>To clinch bye</th>{/if}
								<th>To stay alive</th>
								<th class="left">Remaining</th>
							{/if}
						</tr>
					</thead>
					<tbody>
						{#each view.rows as r (r.roster_id)}
							{@const s = status(r)}
							<tr class:cut={r.seed === view.spots} class:faded={r.spot.out}>
								<td>{r.seed}</td>
								<td class="left name">{r.team}</td>
								<td class="name">{fmt(r.vp)}</td>
								<td><span class="badge {s[0]}">{s[1]}</span></td>
								{#if view.weeksLeft.length}
									<td>{need(r.spot)}</td>
									{#if view.byes}<td>{need(r.bye)}</td>{/if}
									<td>
										{r.spot.clinched ? '✓' : r.spot.out ? '–' : `${fmt(r.spot.toStayAlive)} VP`}
									</td>
									<td class="left small">
										{#each r.opponents as o, i}
											<div>Wk {view.weeksLeft[i]}: {o}</div>
										{/each}
									</td>
								{/if}
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
			{#if view.weeksLeft.length}
				<p class="hint">
					<b>To clinch</b>: VP earned from here that locks it up no matter what anyone else does.
					<b>Needs help</b>: can't lock it up alone, other results have to go their way.
					<b>To stay alive</b>: the fewest VP that could still be enough, with help. A week counts once
					it's in the standings below.
				</p>
			{/if}
		{/if}
	</section>
{/if}

<style>
	.playoffs {
		max-width: 1100px;
		margin: 0 auto;
		padding: 1.5rem 1rem 0.5rem;
	}
	h2 {
		text-align: center;
		margin: 0 0 0.75rem;
	}
	.note,
	.hint {
		text-align: center;
		max-width: 68ch;
		margin: 0 auto 1rem;
		opacity: 0.8;
	}
	.hint {
		font-size: 0.8rem;
		margin-top: 0.75rem;
	}
	.cards {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
		gap: 0.75rem;
		margin-bottom: 1.25rem;
	}
	.card {
		border: 1px solid color-mix(in srgb, currentColor 15%, transparent);
		border-top: 4px solid #b7791f;
		border-radius: 10px;
		padding: 0.7rem 0.9rem;
		text-align: center;
	}
	.card.in {
		border-top-color: #237a36;
	}
	.card.out {
		border-top-color: #c93431;
	}
	.label {
		font-size: 0.75rem;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		opacity: 0.7;
		margin-bottom: 0.25rem;
	}
	.name {
		font-weight: 600;
	}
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
	.small {
		font-size: 0.78rem;
	}
	tr.cut td {
		border-bottom: 3px dashed #c93431;
	}
	tr.faded td {
		opacity: 0.65;
	}
	.badge {
		display: inline-block;
		border-radius: 999px;
		padding: 0.1rem 0.6rem;
		font-size: 0.75rem;
		font-weight: 700;
		color: #fff;
		background: #946200;
	}
	.badge.in {
		background: #237a36;
	}
	.badge.out {
		background: #c93431;
	}
	@media (max-width: 600px) {
		th,
		td {
			padding: 0.4rem 0.3rem;
			font-size: 0.8rem;
		}
	}
</style>
