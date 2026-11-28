package com.ultimatefarmers.block;

import com.mojang.serialization.MapCodec;
import com.ultimatefarmers.block.entity.CuttingBoardBlockEntity;
import com.ultimatefarmers.registry.ModItems;
import java.util.Map;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.BlockWithEntity;
import net.minecraft.block.ShapeContext;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.particle.ItemStackParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;
import org.jspecify.annotations.Nullable;

/**
 * Cutting board: put a cabbage / onion / tomato on it, then use a knife to slice it.
 */
public class CuttingBoardBlock extends BlockWithEntity {
	public static final MapCodec<CuttingBoardBlock> CODEC = createCodec(CuttingBoardBlock::new);
	private static final VoxelShape SHAPE = Block.createCuboidShape(1.0, 0.0, 1.0, 15.0, 2.0, 15.0);

	public CuttingBoardBlock(AbstractBlock.Settings settings) {
		super(settings);
	}

	/** Item placed on the board -> resulting slices item. */
	public static Map<Item, Item> cutResults() {
		return Map.of(
			ModItems.CABBAGE, ModItems.CABBAGE_SLICES,
			ModItems.ONION, ModItems.ONION_SLICES,
			ModItems.TOMATO, ModItems.TOMATO_SLICES
		);
	}

	public static int cutCount(Item item) {
		return item == ModItems.CABBAGE ? 3 : 2;
	}

	public static boolean isCuttable(ItemStack stack) {
		return cutResults().containsKey(stack.getItem());
	}

	@Override
	protected MapCodec<? extends BlockWithEntity> getCodec() {
		return CODEC;
	}

	@Override
	protected VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
		return SHAPE;
	}

	@Nullable
	@Override
	public BlockEntity createBlockEntity(BlockPos pos, BlockState state) {
		return new CuttingBoardBlockEntity(pos, state);
	}

	@Override
	protected ActionResult onUseWithItem(ItemStack stack, BlockState state, World world, BlockPos pos, PlayerEntity player, Hand hand, BlockHitResult hit) {
		if (!(world.getBlockEntity(pos) instanceof CuttingBoardBlockEntity board)) {
			return ActionResult.PASS;
		}

		if (board.isEmpty()) {
			if (isCuttable(stack)) {
				if (!world.isClient()) {
					board.setStack(stack.splitUnlessCreative(1, player));
					world.playSound(null, pos, SoundEvents.BLOCK_WOOD_PLACE, SoundCategory.BLOCKS, 0.8F, 1.2F);
				}
				return ActionResult.SUCCESS;
			}
			return ActionResult.PASS_TO_DEFAULT_BLOCK_ACTION;
		}

		if (stack.isOf(ModItems.KNIFE)) {
			if (world instanceof ServerWorld serverWorld) {
				ItemStack onBoard = board.removeStack();
				Item result = cutResults().get(onBoard.getItem());
				if (result != null) {
					ItemStack slices = new ItemStack(result, cutCount(onBoard.getItem()));
					if (!player.getInventory().insertStack(slices)) {
						player.dropItem(slices, false);
					}
					serverWorld.spawnParticles(new ItemStackParticleEffect(ParticleTypes.ITEM, onBoard),
						pos.getX() + 0.5, pos.getY() + 0.2, pos.getZ() + 0.5, 10, 0.15, 0.05, 0.15, 0.05);
					serverWorld.playSound(null, pos, SoundEvents.ENTITY_SHEEP_SHEAR, SoundCategory.BLOCKS, 0.8F,
						0.9F + serverWorld.random.nextFloat() * 0.3F);
					stack.damage(1, player, hand);
				} else {
					board.setStack(onBoard);
				}
			}
			return ActionResult.SUCCESS;
		}

		return ActionResult.PASS_TO_DEFAULT_BLOCK_ACTION;
	}

	@Override
	protected ActionResult onUse(BlockState state, World world, BlockPos pos, PlayerEntity player, BlockHitResult hit) {
		if (world.getBlockEntity(pos) instanceof CuttingBoardBlockEntity board && !board.isEmpty()) {
			if (!world.isClient()) {
				ItemStack taken = board.removeStack();
				if (!player.getInventory().insertStack(taken)) {
					player.dropItem(taken, false);
				}
				world.playSound(null, pos, SoundEvents.ENTITY_ITEM_PICKUP, SoundCategory.BLOCKS, 0.5F, 1.0F);
			}
			return ActionResult.SUCCESS;
		}
		return ActionResult.PASS;
	}
}
