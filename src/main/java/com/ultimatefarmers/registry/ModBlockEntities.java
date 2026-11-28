package com.ultimatefarmers.registry;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.block.entity.CookingPotBlockEntity;
import com.ultimatefarmers.block.entity.CuttingBoardBlockEntity;
import net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder;
import net.minecraft.block.entity.BlockEntityType;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;

public final class ModBlockEntities {
	public static final BlockEntityType<CuttingBoardBlockEntity> CUTTING_BOARD = Registry.register(
		Registries.BLOCK_ENTITY_TYPE, UltimateFarmers.id("cutting_board"),
		FabricBlockEntityTypeBuilder.create(CuttingBoardBlockEntity::new, ModBlocks.CUTTING_BOARD).build()
	);
	public static final BlockEntityType<CookingPotBlockEntity> COOKING_POT = Registry.register(
		Registries.BLOCK_ENTITY_TYPE, UltimateFarmers.id("cooking_pot"),
		FabricBlockEntityTypeBuilder.create(CookingPotBlockEntity::new, ModBlocks.COOKING_POT).build()
	);

	private ModBlockEntities() {
	}

	public static void init() {
	}
}
