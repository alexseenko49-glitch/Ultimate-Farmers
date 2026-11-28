package com.ultimatefarmers.registry;

import com.ultimatefarmers.UltimateFarmers;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.Function;
import net.minecraft.block.Block;
import net.minecraft.component.type.FoodComponent;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.Items;
import net.minecraft.item.ToolMaterial;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;

public final class ModItems {
	private static final List<Item> ALL = new ArrayList<>();
	public static final List<Item> ALL_ITEMS = Collections.unmodifiableList(ALL);

	// Produce
	public static final Item RICE = food("rice", ModFoods.RICE);
	public static final Item STRAWBERRY = food("strawberry", ModFoods.STRAWBERRY);
	public static final Item CABBAGE = food("cabbage", ModFoods.CABBAGE);
	public static final Item BLACKBERRY = food("blackberry", ModFoods.BLACKBERRY);
	public static final Item TOMATO = food("tomato", ModFoods.TOMATO);
	public static final Item ONION = food("onion", ModFoods.ONION);
	public static final Item CORN = food("corn", ModFoods.CORN);

	// Seeds / planting items
	public static final Item RICE_SEEDS = seeds("rice_seeds", ModBlocks.RICE_CROP);
	public static final Item STRAWBERRY_BUSH = register("strawberry_bush",
		settings -> new BlockItem(ModBlocks.STRAWBERRY_BUSH, settings), new Item.Settings().useBlockPrefixedTranslationKey());
	public static final Item CABBAGE_SEEDS = seeds("cabbage_seeds", ModBlocks.CABBAGE_CROP);
	public static final Item BLACKBERRY_BUSH = register("blackberry_bush",
		settings -> new BlockItem(ModBlocks.BLACKBERRY_BUSH, settings), new Item.Settings().useBlockPrefixedTranslationKey());
	public static final Item TOMATO_SEEDS = seeds("tomato_seeds", ModBlocks.TOMATO_CROP);
	public static final Item ONION_SEEDS = seeds("onion_seeds", ModBlocks.ONION_CROP);
	public static final Item CORN_SEEDS = seeds("corn_seeds", ModBlocks.CORN_CROP);

	// Tools
	public static final Item KNIFE = register("knife", Item::new,
		new Item.Settings().sword(ToolMaterial.IRON, 0.5F, -2.0F).maxDamage(250));

	// Slices
	public static final Item TOMATO_SLICES = food("tomato_slices", ModFoods.SLICES);
	public static final Item CABBAGE_SLICES = food("cabbage_slices", ModFoods.SLICES);
	public static final Item ONION_SLICES = food("onion_slices", ModFoods.SLICES);

	// Dishes
	public static final Item VEGETABLE_SALAD = dish("vegetable_salad", ModFoods.VEGETABLE_SALAD);
	public static final Item BERRY_SALAD = dish("berry_salad", ModFoods.BERRY_SALAD);
	public static final Item VEGETABLE_SOUP = dish("vegetable_soup", ModFoods.VEGETABLE_SOUP);
	public static final Item TOMATO_SOUP = dish("tomato_soup", ModFoods.TOMATO_SOUP);
	public static final Item ONION_SOUP = dish("onion_soup", ModFoods.ONION_SOUP);
	public static final Item CORN_SOUP = dish("corn_soup", ModFoods.CORN_SOUP);
	public static final Item RICE_BOWL = dish("rice_bowl", ModFoods.RICE_BOWL);

	// Block items
	public static final Item CUTTING_BOARD = register("cutting_board",
		settings -> new BlockItem(ModBlocks.CUTTING_BOARD, settings), new Item.Settings().useBlockPrefixedTranslationKey());
	public static final Item COOKING_POT = register("cooking_pot",
		settings -> new BlockItem(ModBlocks.COOKING_POT, settings), new Item.Settings().useBlockPrefixedTranslationKey());

	private ModItems() {
	}

	private static Item food(String id, FoodComponent food) {
		return register(id, Item::new, new Item.Settings().food(food));
	}

	private static Item dish(String id, FoodComponent food) {
		return register(id, Item::new, new Item.Settings().maxCount(16).food(food).useRemainder(Items.BOWL));
	}

	private static Item seeds(String id, Block crop) {
		return register(id, settings -> new BlockItem(crop, settings), new Item.Settings().useItemPrefixedTranslationKey());
	}

	private static Item register(String id, Function<Item.Settings, Item> factory, Item.Settings settings) {
		RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, UltimateFarmers.id(id));
		Item item = factory.apply(settings.registryKey(key));
		if (item instanceof BlockItem blockItem) {
			blockItem.appendBlocks(Item.BLOCK_ITEMS, item);
		}
		Registry.register(Registries.ITEM, key, item);
		ALL.add(item);
		return item;
	}

	public static void init() {
	}
}
