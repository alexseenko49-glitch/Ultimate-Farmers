package com.ultimatefarmers.registry;

import net.minecraft.component.type.FoodComponent;

public final class ModFoods {
	public static final FoodComponent RICE = food(1, 0.3F);
	public static final FoodComponent STRAWBERRY = food(2, 0.3F);
	public static final FoodComponent CABBAGE = food(3, 0.4F);
	public static final FoodComponent BLACKBERRY = food(2, 0.3F);
	public static final FoodComponent TOMATO = food(3, 0.4F);
	public static final FoodComponent ONION = food(2, 0.3F);
	public static final FoodComponent CORN = food(3, 0.5F);
	public static final FoodComponent SLICES = food(1, 0.2F);

	public static final FoodComponent VEGETABLE_SALAD = food(6, 0.6F);
	public static final FoodComponent BERRY_SALAD = food(6, 0.5F);
	public static final FoodComponent VEGETABLE_SOUP = food(10, 0.8F);
	public static final FoodComponent TOMATO_SOUP = food(7, 0.6F);
	public static final FoodComponent ONION_SOUP = food(6, 0.6F);
	public static final FoodComponent CORN_SOUP = food(7, 0.7F);
	public static final FoodComponent RICE_BOWL = food(6, 0.6F);

	private ModFoods() {
	}

	private static FoodComponent food(int nutrition, float saturation) {
		return new FoodComponent.Builder().nutrition(nutrition).saturationModifier(saturation).build();
	}
}
