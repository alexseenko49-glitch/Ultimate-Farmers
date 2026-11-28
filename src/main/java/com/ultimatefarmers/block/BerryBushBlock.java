package com.ultimatefarmers.block;

import com.mojang.serialization.MapCodec;
import com.ultimatefarmers.skill.SkillManager;
import java.util.function.Supplier;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Fertilizable;
import net.minecraft.block.PlantBlock;
import net.minecraft.block.ShapeContext;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.IntProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;
import net.minecraft.world.WorldView;
import net.minecraft.world.event.GameEvent;

/**
 * A berry bush (strawberry / blackberry). 4 stages; right-click when mature (age 3) to pick berries,
 * which resets the bush to age 1. Unlike sweet berry bushes it does not hurt entities.
 */
public class BerryBushBlock extends PlantBlock implements Fertilizable {
	public static final int MAX_AGE = 3;
	public static final IntProperty AGE = Properties.AGE_3;
	private static final VoxelShape SMALL_SHAPE = Block.createColumnShape(10.0, 0.0, 8.0);
	private static final VoxelShape LARGE_SHAPE = Block.createColumnShape(14.0, 0.0, 16.0);

	private final Supplier<Item> berry;
	private final Supplier<Item> bushItem;
	private final MapCodec<BerryBushBlock> codec;

	public BerryBushBlock(AbstractBlock.Settings settings, Supplier<Item> berry, Supplier<Item> bushItem) {
		super(settings);
		this.berry = berry;
		this.bushItem = bushItem;
		this.codec = createCodec(s -> new BerryBushBlock(s, berry, bushItem));
		this.setDefaultState(this.stateManager.getDefaultState().with(AGE, 0));
	}

	@Override
	protected MapCodec<? extends PlantBlock> getCodec() {
		return this.codec;
	}

	public boolean isMature(BlockState state) {
		return state.get(AGE) >= MAX_AGE;
	}

	@Override
	protected ItemStack getPickStack(WorldView world, BlockPos pos, BlockState state, boolean includeData) {
		return new ItemStack(this.bushItem.get());
	}

	@Override
	protected VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
		return state.get(AGE) == 0 ? SMALL_SHAPE : LARGE_SHAPE;
	}

	@Override
	protected boolean hasRandomTicks(BlockState state) {
		return state.get(AGE) < MAX_AGE;
	}

	@Override
	protected void randomTick(BlockState state, ServerWorld world, BlockPos pos, Random random) {
		int age = state.get(AGE);
		if (age < MAX_AGE && random.nextInt(5) == 0 && world.getBaseLightLevel(pos.up(), 0) >= 9) {
			BlockState newState = state.with(AGE, age + 1);
			world.setBlockState(pos, newState, Block.NOTIFY_LISTENERS);
			world.emitGameEvent(GameEvent.BLOCK_CHANGE, pos, GameEvent.Emitter.of(newState));
		}
	}

	@Override
	protected ActionResult onUseWithItem(ItemStack stack, BlockState state, World world, BlockPos pos, PlayerEntity player, Hand hand, BlockHitResult hit) {
		if (!this.isMature(state) && stack.isOf(Items.BONE_MEAL)) {
			return ActionResult.PASS;
		}
		return super.onUseWithItem(stack, state, world, pos, player, hand, hit);
	}

	@Override
	protected ActionResult onUse(BlockState state, World world, BlockPos pos, PlayerEntity player, BlockHitResult hit) {
		if (!this.isMature(state)) {
			return super.onUse(state, world, pos, player, hit);
		}
		if (world instanceof ServerWorld serverWorld) {
			int count = 1 + serverWorld.random.nextInt(2);
			if (player instanceof ServerPlayerEntity serverPlayer) {
				count += SkillManager.rollHarvesterBonus(serverPlayer, count);
				SkillManager.addXp(serverPlayer, 1);
			}
			Block.dropStack(serverWorld, pos, new ItemStack(this.berry.get(), count));
			serverWorld.playSound(null, pos, SoundEvents.BLOCK_SWEET_BERRY_BUSH_PICK_BERRIES, SoundCategory.BLOCKS, 1.0F,
				0.8F + serverWorld.random.nextFloat() * 0.4F);
			BlockState newState = state.with(AGE, 1);
			serverWorld.setBlockState(pos, newState, Block.NOTIFY_LISTENERS);
			serverWorld.emitGameEvent(GameEvent.BLOCK_CHANGE, pos, GameEvent.Emitter.of(player, newState));
		}
		return ActionResult.SUCCESS;
	}

	@Override
	protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
		builder.add(AGE);
	}

	@Override
	public boolean isFertilizable(WorldView world, BlockPos pos, BlockState state) {
		return state.get(AGE) < MAX_AGE;
	}

	@Override
	public boolean canGrow(World world, Random random, BlockPos pos, BlockState state) {
		return true;
	}

	@Override
	public void grow(ServerWorld world, Random random, BlockPos pos, BlockState state) {
		world.setBlockState(pos, state.with(AGE, Math.min(MAX_AGE, state.get(AGE) + 1)), Block.NOTIFY_LISTENERS);
	}
}
