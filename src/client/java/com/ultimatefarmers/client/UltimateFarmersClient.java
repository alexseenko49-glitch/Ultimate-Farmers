package com.ultimatefarmers.client;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.client.render.CuttingBoardBlockEntityRenderer;
import com.ultimatefarmers.client.screen.CookingPotScreen;
import com.ultimatefarmers.client.screen.FarmingSkillsScreen;
import com.ultimatefarmers.network.SyncSkillsPayload;
import com.ultimatefarmers.registry.ModBlockEntities;
import com.ultimatefarmers.registry.ModBlocks;
import com.ultimatefarmers.registry.ModScreenHandlers;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.BlockRenderLayerMap;
import net.minecraft.client.gui.screen.ingame.HandledScreens;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.render.BlockRenderLayer;
import net.minecraft.client.render.block.entity.BlockEntityRendererFactories;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

public class UltimateFarmersClient implements ClientModInitializer {
	public static final KeyBinding.Category CATEGORY = KeyBinding.Category.create(UltimateFarmers.id("main"));
	public static KeyBinding openSkillsKey;

	@Override
	public void onInitializeClient() {
		BlockRenderLayerMap.putBlocks(BlockRenderLayer.CUTOUT,
			ModBlocks.RICE_CROP, ModBlocks.CABBAGE_CROP, ModBlocks.TOMATO_CROP, ModBlocks.ONION_CROP, ModBlocks.CORN_CROP,
			ModBlocks.STRAWBERRY_BUSH, ModBlocks.BLACKBERRY_BUSH, ModBlocks.COOKING_POT);

		HandledScreens.register(ModScreenHandlers.COOKING_POT, CookingPotScreen::new);
		BlockEntityRendererFactories.register(ModBlockEntities.CUTTING_BOARD, CuttingBoardBlockEntityRenderer::new);

		ClientPlayNetworking.registerGlobalReceiver(SyncSkillsPayload.ID, (payload, context) -> ClientSkillState.set(payload.data()));

		openSkillsKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
			"key.ultimatefarmers.open_skills", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_K, CATEGORY));

		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			while (openSkillsKey.wasPressed()) {
				if (client.player != null && client.currentScreen == null) {
					client.setScreen(new FarmingSkillsScreen());
				}
			}
		});
	}
}
