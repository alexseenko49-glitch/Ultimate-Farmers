package com.ultimatefarmers.registry;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.block.BerryBushBlock;
import com.ultimatefarmers.block.CookingPotBlock;
import com.ultimatefarmers.block.CuttingBoardBlock;
import com.ultimatefarmers.block.ModCropBlock;
import java.util.function.Function;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.MapColor;
import net.minecraft.block.enums.NoteBlockInstrument;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.sound.BlockSoundGroup;

public final class ModBlocks {
	public static final Block RICE_CROP = registerCrop("rice_crop", () -> ModItems.RICE_SEEDS);
	public static final Block CABBAGE_CROP = registerCrop("cabbage_crop", () -> ModItems.CABBAGE_SEEDS);
	public static final Block TOMATO_CROP = registerCrop("tomato_crop", () -> ModItems.TOMATO_SEEDS);
	public static final Block ONION_CROP = registerCrop("onion_crop", () -> ModItems.ONION_SEEDS);
	public static final Block CORN_CROP = registerCrop("corn_crop", () -> ModItems.CORN_SEEDS);

	public static final Block STRAWBERRY_BUSH = register(
		"strawberry_bush",
		settings -> new BerryBushBlock(settings, () -> ModItems.STRAWBERRY, () -> ModItems.STRAWBERRY_BUSH),
		bushSettings()
	);
	public static final Block BLACKBERRY_BUSH = register(
		"blackberry_bush",
		settings -> new BerryBushBlock(settings, () -> ModItems.BLACKBERRY, () -> ModItems.BLACKBERRY_BUSH),
		bushSettings()
	);

	public static final Block CUTTING_BOARD = register(
		"cutting_board",
		CuttingBoardBlock::new,
		AbstractBlock.Settings.create()
			.mapColor(MapColor.OAK_TAN)
			.instrument(NoteBlockInstrument.BASS)
			.strength(0.8F)
			.sounds(BlockSoundGroup.WOOD)
			.nonOpaque()
			.burnable()
	);

	public static final Block COOKING_POT = register(
		"cooking_pot",
		CookingPotBlock::new,
		AbstractBlock.Settings.create()
			.mapColor(MapColor.IRON_GRAY)
			.requiresTool()
			.strength(2.5F, 6.0F)
			.sounds(BlockSoundGroup.LANTERN)
			.nonOpaque()
	);

	private ModBlocks() {
	}

	private static AbstractBlock.Settings cropSettings() {
		return AbstractBlock.Settings.create()
			.mapColor(MapColor.DARK_GREEN)
			.noCollision()
			.ticksRandomly()
			.breakInstantly()
			.sounds(BlockSoundGroup.CROP)
			.pistonBehavior(PistonBehavior.DESTROY);
	}

	private static AbstractBlock.Settings bushSettings() {
		return AbstractBlock.Settings.create()
			.mapColor(MapColor.DARK_GREEN)
			.ticksRandomly()
			.noCollision()
			.breakInstantly()
			.sounds(BlockSoundGroup.SWEET_BERRY_BUSH)
			.pistonBehavior(PistonBehavior.DESTROY);
	}

	private static Block registerCrop(String id, java.util.function.Supplier<net.minecraft.item.Item> seeds) {
		return register(id, settings -> new ModCropBlock(settings, seeds), cropSettings());
	}

	private static Block register(String id, Function<AbstractBlock.Settings, Block> factory, AbstractBlock.Settings settings) {
		RegistryKey<Block> key = RegistryKey.of(RegistryKeys.BLOCK, UltimateFarmers.id(id));
		Block block = factory.apply(settings.registryKey(key));
		return Registry.register(Registries.BLOCK, key, block);
	}

	public static void init() {
	}
}
