import asyncio

from app.ingestion.client import PokeApiClient

NUM_TYPES = 18  # ids 1-18 are the real types; higher ids are "unknown"/"shadow"


async def main() -> None:
    async with PokeApiClient() as client:
        print("Fetching types...")
        await asyncio.gather(*(client.fetch("type", i) for i in range(1, NUM_TYPES + 1)))

        print("Discovering moves...")
        move_ids = await client.list_resource_ids("move")
        print(f"Fetching {len(move_ids)} moves...")
        await asyncio.gather(*(client.fetch("move", i) for i in move_ids))

        print("Discovering species...")
        species_ids = await client.list_resource_ids("pokemon-species")
        print(f"Fetching {len(species_ids)} pokemon (default forms)...")
        await asyncio.gather(*(client.fetch("pokemon", i) for i in species_ids))

    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
