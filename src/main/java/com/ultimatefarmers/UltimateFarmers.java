package com.ultimatefarmers;

import com.ultimatefarmers.network.ModNetworking;
import com.ultimatefarmers.registry.ModBlockEntities;
import com.ultimatefarmers.registry.ModBlocks;
import com.ultimatefarmers.registry.ModItemGroups;
import com.ultimatefarmers.registry.ModItems;
import com.ultimatefarmers.registry.ModLootModifiers;
import com.ultimatefarmers.registry.ModScreenHandlers;
import com.ultimatefarmers.skill.SkillEvents;
import com.ultimatefarmers.skill.SkillManager;
import net.fabricmc.api.ModInitializer;
import net.minecraft.util.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class UltimateFarmers implements ModInitializer {
	public static final String MOD_ID = "ultimatefarmers";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	public static Identifier id(String path) {
		return Identifier.of(MOD_ID, path);
	}

	@Override
	public void onInitialize() {
		ModBlocks.init();
		ModItems.init();
		ModBlockEntities.init();
		ModScreenHandlers.init();
		ModItemGroups.init();
		ModLootModifiers.init();
		SkillManager.init();
		ModNetworking.init();
		SkillEvents.init();
		LOGGER.info("Ultimate Farmers initialized");
	}
}
