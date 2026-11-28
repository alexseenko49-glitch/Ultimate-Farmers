package com.ultimatefarmers.cooking;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;

/**
 * A shapeless cooking pot recipe. Ingredients map item -> required count. The recipe matches when the
 * set of distinct items in the ingredient slots is exactly the set of recipe items (empty slots are
 * ignored) and there is at least the required amount of each item.
 */
public record CookingPotRecipe(String id, Map<Item, Integer> ingredients, Item result, int cookTime) {

	public Map<Item, Integer> resolvedIngredients() {
		return this.ingredients;
	}

	public boolean matches(List<ItemStack> inputs) {
		Map<Item, Integer> available = new HashMap<>();
		for (ItemStack stack : inputs) {
			if (!stack.isEmpty()) {
				available.merge(stack.getItem(), stack.getCount(), Integer::sum);
			}
		}
		Map<Item, Integer> required = this.resolvedIngredients();
		if (!available.keySet().equals(required.keySet())) {
			return false;
		}
		for (Map.Entry<Item, Integer> entry : required.entrySet()) {
			if (available.get(entry.getKey()) < entry.getValue()) {
				return false;
			}
		}
		return true;
	}

	/** Removes one batch of ingredients from the given stacks (which must match). */
	public void consume(List<ItemStack> inputs) {
		for (Map.Entry<Item, Integer> entry : this.resolvedIngredients().entrySet()) {
			int remaining = entry.getValue();
			for (ItemStack stack : inputs) {
				if (remaining <= 0) {
					break;
				}
				if (stack.isOf(entry.getKey())) {
					int take = Math.min(remaining, stack.getCount());
					stack.decrement(take);
					remaining -= take;
				}
			}
		}
	}

	public ItemStack createResult() {
		return new ItemStack(this.result);
	}
}
