<script>
	import CustomStandings from '$lib/CustomStandings.svelte';
</script>

<svelte:head>
	<title>Standings</title>
</svelte:head>

<CustomStandings />

<p class="weekly-link"><a href="/weekly-standings">See the week-by-week breakdown →</a></p>

<style>
	.weekly-link {
		text-align: center;
		margin: -1rem 0 2rem;
	}
</style>
