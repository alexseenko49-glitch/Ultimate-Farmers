package com.ultimatefarmers.registry;

import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.minecraft.block.Blocks;
import net.minecraft.item.Item;
import net.minecraft.loot.LootPool;
import net.minecraft.loot.condition.RandomChanceLootCondition;
import net.minecraft.loot.entry.ItemEntry;
import net.minecraft.loot.provider.number.ConstantLootNumberProvider;

/** Breaking short grass / tall grass has a chance to drop one of the mod's seeds. */
public final class ModLootModifiers {
	private ModLootModifiers() {
	}

	public static void init() {
		LootTableEvents.MODIFY.register((key, tableBuilder, source, registries) -> {
			if (!source.isBuiltin()) {
				return;
			}
			boolean shortGrass = Blocks.SHORT_GRASS.getLootTableKey().map(key::equals).orElse(false);
			boolean tallGrass = Blocks.TALL_GRASS.getLootTableKey().map(key::equals).orElse(false);
			if (!shortGrass && !tallGrass) {
				return;
			}
			LootPool.Builder pool = LootPool.builder()
				.rolls(ConstantLootNumberProvider.create(1.0F))
				.conditionally(RandomChanceLootCondition.builder(shortGrass ? 0.08F : 0.05F));
			Item[] seeds = {
				ModItems.RICE_SEEDS, ModItems.CABBAGE_SEEDS, ModItems.TOMATO_SEEDS, ModItems.ONION_SEEDS,
				ModItems.CORN_SEEDS, ModItems.STRAWBERRY_BUSH, ModItems.BLACKBERRY_BUSH
			};
			for (Item seed : seeds) {
				pool.with(ItemEntry.builder(seed));
			}
			tableBuilder.pool(pool);
		});
	}
}
