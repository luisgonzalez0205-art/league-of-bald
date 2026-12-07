// Clinch / elimination math for the VP standings.
//
// In a week, a team's VP = field * (teams outscored) + (h2h - field) if it won its matchup.
// So the most VP any group of teams can earn together in a week is known exactly: they take
// the top scores, and win every matchup except the ones they play against each other.
// A finish is ruled out when it would need some group to earn more than that.
// Ties in VP count against a team for clinching and in its favor for staying alive,
// so "clinched" and "out" never depend on the points-for tiebreaker.

const EPS = 1e-9;

const bits = (mask) => {
	const out = [];
	for (let i = 0; mask; i++, mask >>= 1) if (mask & 1) out.push(i);
	return out;
};

// cap[mask] = most VP that group of teams can earn over the remaining weeks.
// schedule: one entry per week, each a list of [a, b] team indexes (null = matchups unknown)
function groupCaps(n, schedule, h2h, field) {
	const cap = new Float64Array(1 << n);
	for (let mask = 1; mask < 1 << n; mask++) {
		const m = bits(mask).length;
		const beat = m * (n - 1) - (m * (m - 1)) / 2;
		for (const pairs of schedule) {
			const wins = pairs
				? pairs.filter(([a, b]) => mask & ((1 << a) | (1 << b))).length
				: Math.min(m, Math.floor(n / 2));
			cap[mask] += field * beat + (h2h - field) * wins;
		}
	}
	return cap;
}

// Is there a group of `size` teams (from `pool`) whose every subgroup passes ok(mask, sum)?
function someGroup(pool, size, value, ok, start = [[0, 0]]) {
	const search = (from, left, subs) => {
		if (!left) return true;
		for (let p = from; p <= pool.length - left; p++) {
			const t = pool[p];
			const added = subs.map(([mask, sum]) => [mask | (1 << t), sum + value(t)]);
			if (added.every(([mask, sum]) => ok(mask, sum)) && search(p + 1, left - 1, subs.concat(added)))
				return true;
		}
		return false;
	};
	return search(0, size, start);
}

// vp: current totals. Returns, for each team, with `spots` places available:
//   clinched / out
//   toClinch: VP that guarantees a spot no matter what else happens (null = needs help)
//   toStayAlive: fewest VP that could still be enough (null = out)
//   max: most VP the team can still earn
export function playoffPicture({ vp, schedule, spots, h2h, field }) {
	const n = vp.length;
	const full = (1 << n) - 1;
	const cap = groupCaps(n, schedule, h2h, field);

	return vp.map((mine, i) => {
		const others = vp.map((_, j) => j).filter((j) => j !== i);
		const max = cap[1 << i];

		// Earning x more, could `spots` other teams still all catch or pass this one?
		const canMiss = (x) =>
			someGroup(
				others,
				spots,
				(j) => Math.max(0, mine + x - vp[j]),
				(mask, need) => need <= cap[mask] + EPS,
				[[0, 0], [1 << i, x]]
			);

		// Earning x more, could enough other teams all finish level or behind?
		const canMake = (x) =>
			someGroup(
				others.filter((j) => vp[j] <= mine + x + EPS),
				n - spots,
				(j) => mine + x - vp[j],
				(mask, room) => room >= cap[full] - cap[full ^ mask] - EPS
			);

		const first = (test) => {
			for (let x = 0; x <= max + EPS; x++) if (test(x)) return x;
			return null;
		};
		const toClinch = first((x) => !canMiss(x));
		const toStayAlive = first(canMake);
		return { clinched: toClinch === 0, out: toStayAlive === null, toClinch, toStayAlive, max };
	});
}
