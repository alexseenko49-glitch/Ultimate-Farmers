package com.ultimatefarmers.skill;

import com.ultimatefarmers.block.BerryBushBlock;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.CropBlock;
import net.minecraft.block.Fertilizable;
import net.minecraft.block.PlantBlock;
import net.minecraft.block.StemBlock;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;

/** Server-side skill effects: XP from harvesting, Harvester bonus drops and Green Thumb growth aura. */
public final class SkillEvents {
	private static final int GREEN_THUMB_RADIUS = 4;

	private SkillEvents() {
	}

	public static void init() {
		PlayerBlockBreakEvents.AFTER.register((world, player, pos, state, blockEntity) -> {
			if (!(world instanceof ServerWorld serverWorld) || !(player instanceof ServerPlayerEntity serverPlayer)) {
				return;
			}
			if (!isMatureCrop(state)) {
				return;
			}
			SkillManager.addXp(serverPlayer, 1);
			if (!serverPlayer.isCreative() && SkillManager.rollHarvester(serverPlayer)) {
				// Harvester: roll the block's drops one more time.
				Block.dropStacks(state, serverWorld, pos, blockEntity, serverPlayer, serverPlayer.getMainHandStack());
			}
		});

		ServerTickEvents.END_SERVER_TICK.register(server -> {
			if (server.getTicks() % 20 != 0) {
				return;
			}
			for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
				int level = SkillManager.get(player).level(Skill.GREEN_THUMB);
				if (level > 0 && !player.isSpectator()) {
					applyGreenThumb(player.getEntityWorld(), player.getBlockPos(), level, player.getRandom());
				}
			}
		});

		ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> SkillManager.sync(newPlayer));
	}

	public static boolean isMatureCrop(BlockState state) {
		Block block = state.getBlock();
		if (block instanceof CropBlock crop) {
			return crop.isMature(state);
		}
		if (block instanceof BerryBushBlock bush) {
			return bush.isMature(state);
		}
		return false;
	}

	/**
	 * Green Thumb: every second, gives {@code 3 * level} extra random ticks to plants (crops, stems, bushes...)
	 * within a 4 block radius of the player.
	 */
	private static void applyGreenThumb(ServerWorld world, BlockPos center, int level, Random random) {
		int attempts = 3 * level;
		BlockPos.Mutable pos = new BlockPos.Mutable();
		for (int i = 0; i < attempts; i++) {
			pos.set(
				center.getX() + random.nextBetween(-GREEN_THUMB_RADIUS, GREEN_THUMB_RADIUS),
				center.getY() + random.nextBetween(-2, 2),
				center.getZ() + random.nextBetween(-GREEN_THUMB_RADIUS, GREEN_THUMB_RADIUS)
			);
			BlockState state = world.getBlockState(pos);
			Block block = state.getBlock();
			boolean plant = block instanceof CropBlock || block instanceof StemBlock || block instanceof BerryBushBlock
				|| (block instanceof PlantBlock && block instanceof Fertilizable);
			if (plant && state.hasRandomTicks()) {
				state.randomTick(world, pos.toImmutable(), random);
			}
		}
	}
}
