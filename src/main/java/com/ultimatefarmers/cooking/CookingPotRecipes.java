package com.ultimatefarmers.cooking;

import com.ultimatefarmers.registry.ModItems;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;

/**
 * Code-defined cooking pot recipes (class is initialized lazily, after items are registered). Every recipe consumes one bowl and needs a heat source below the pot.
 */
public final class CookingPotRecipes {
	public static final int DEFAULT_COOK_TIME = 200;
	private static final List<CookingPotRecipe> RECIPES = new ArrayList<>();

	static {
		add("vegetable_salad", ModItems.VEGETABLE_SALAD,
			ing(ModItems.CABBAGE_SLICES, 1, ModItems.TOMATO_SLICES, 1, ModItems.ONION_SLICES, 1));
		add("berry_salad", ModItems.BERRY_SALAD,
			ing(ModItems.STRAWBERRY, 2, ModItems.BLACKBERRY, 2));
		add("vegetable_soup", ModItems.VEGETABLE_SOUP,
			ing(ModItems.CABBAGE_SLICES, 1, ModItems.ONION_SLICES, 1, ModItems.TOMATO_SLICES, 1,
				ModItems.CORN, 1, Items.CARROT, 1, Items.POTATO, 1));
		add("tomato_soup", ModItems.TOMATO_SOUP,
			ing(ModItems.TOMATO_SLICES, 2, ModItems.ONION_SLICES, 1));
		add("onion_soup", ModItems.ONION_SOUP,
			ing(ModItems.ONION_SLICES, 3));
		add("corn_soup", ModItems.CORN_SOUP,
			ing(ModItems.CORN, 2, ModItems.ONION_SLICES, 1));
		add("rice_bowl", ModItems.RICE_BOWL,
			ing(ModItems.RICE, 2));
	}

	private CookingPotRecipes() {
	}

	@SuppressWarnings("unchecked")
	private static Map<Item, Integer> ing(Object... pairs) {
		Map<Item, Integer> map = new LinkedHashMap<>();
		for (int i = 0; i < pairs.length; i += 2) {
			map.put((Item) pairs[i], (Integer) pairs[i + 1]);
		}
		return map;
	}

	private static void add(String id, Item result, Map<Item, Integer> ingredients) {
		RECIPES.add(new CookingPotRecipe(id, ingredients, result, DEFAULT_COOK_TIME));
	}

	public static List<CookingPotRecipe> all() {
		return Collections.unmodifiableList(RECIPES);
	}

	public static Optional<CookingPotRecipe> find(List<ItemStack> inputs) {
		for (CookingPotRecipe recipe : RECIPES) {
			if (recipe.matches(inputs)) {
				return Optional.of(recipe);
			}
		}
		return Optional.empty();
	}

	/** Whether the item is used by any recipe (used for shift-click routing). */
	public static boolean isIngredient(ItemStack stack) {
		for (CookingPotRecipe recipe : RECIPES) {
			if (recipe.resolvedIngredients().containsKey(stack.getItem())) {
				return true;
			}
		}
		return false;
	}
}
