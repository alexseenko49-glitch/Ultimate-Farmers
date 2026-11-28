package com.ultimatefarmers.registry;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.screen.CookingPotScreenHandler;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.resource.featuretoggle.FeatureFlags;
import net.minecraft.screen.ScreenHandlerType;

public final class ModScreenHandlers {
	public static final ScreenHandlerType<CookingPotScreenHandler> COOKING_POT = Registry.register(
		Registries.SCREEN_HANDLER, UltimateFarmers.id("cooking_pot"),
		new ScreenHandlerType<>(CookingPotScreenHandler::new, FeatureFlags.VANILLA_FEATURES)
	);

	private ModScreenHandlers() {
	}

	public static void init() {
	}
}
