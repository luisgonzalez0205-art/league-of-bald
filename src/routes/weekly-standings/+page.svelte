<script>
	import WeeklyStandings from '$lib/WeeklyStandings.svelte';
</script>

<svelte:head>
	<title>Weekly Standings</title>
</svelte:head>

<h1>Weekly Standings</h1>
<WeeklyStandings />
<p class="back"><a href="/standings">Back to standings</a></p>

<style>
	h1 {
		text-align: center;
		margin-top: 1.5rem;
	}
	.back {
		text-align: center;
		font-size: 0.85rem;
		margin: -2rem 0 2rem;
	}
</style>
