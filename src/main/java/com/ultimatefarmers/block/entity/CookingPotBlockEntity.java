package com.ultimatefarmers.block.entity;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.cooking.CookingPotRecipe;
import com.ultimatefarmers.cooking.CookingPotRecipes;
import com.ultimatefarmers.registry.ModBlockEntities;
import com.ultimatefarmers.screen.CookingPotScreenHandler;
import com.ultimatefarmers.skill.Skill;
import java.util.List;
import java.util.Optional;
import net.minecraft.block.BlockState;
import net.minecraft.block.entity.LockableContainerBlockEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.Inventories;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.tag.TagKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.screen.PropertyDelegate;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.state.property.Properties;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.text.Text;
import net.minecraft.util.collection.DefaultedList;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

/**
 * Cooking pot inventory: slots 0-5 ingredients, 6 bowl, 7 output.
 */
public class CookingPotBlockEntity extends LockableContainerBlockEntity {
	public static final int INGREDIENT_SLOTS = 6;
	public static final int BOWL_SLOT = 6;
	public static final int OUTPUT_SLOT = 7;
	public static final int SIZE = 8;
	public static final TagKey<net.minecraft.block.Block> HEAT_SOURCES = TagKey.of(RegistryKeys.BLOCK, UltimateFarmers.id("heat_sources"));

	private DefaultedList<ItemStack> inventory = DefaultedList.ofSize(SIZE, ItemStack.EMPTY);
	private int progress;
	private int maxProgress = CookingPotRecipes.DEFAULT_COOK_TIME;
	private boolean heated;
	/** Chef skill level of the last player who opened the pot. */
	private int chefLevel;

	private final PropertyDelegate properties = new PropertyDelegate() {
		@Override
		public int get(int index) {
			return switch (index) {
				case 0 -> CookingPotBlockEntity.this.progress;
				case 1 -> CookingPotBlockEntity.this.maxProgress;
				case 2 -> CookingPotBlockEntity.this.heated ? 1 : 0;
				default -> 0;
			};
		}

		@Override
		public void set(int index, int value) {
			switch (index) {
				case 0 -> CookingPotBlockEntity.this.progress = value;
				case 1 -> CookingPotBlockEntity.this.maxProgress = value;
				case 2 -> CookingPotBlockEntity.this.heated = value != 0;
				default -> {
				}
			}
		}

		@Override
		public int size() {
			return 3;
		}
	};

	public CookingPotBlockEntity(BlockPos pos, BlockState state) {
		super(ModBlockEntities.COOKING_POT, pos, state);
	}

	public void setChefLevel(int chefLevel) {
		this.chefLevel = Math.max(0, Math.min(Skill.MAX_LEVEL, chefLevel));
		this.markDirty();
	}

	public static boolean isHeated(World world, BlockPos pos) {
		BlockState below = world.getBlockState(pos.down());
		if (!below.isIn(HEAT_SOURCES)) {
			return false;
		}
		return !below.contains(Properties.LIT) || below.get(Properties.LIT);
	}

	@Override
	protected Text getContainerName() {
		return Text.translatable("container.ultimatefarmers.cooking_pot");
	}

	@Override
	protected DefaultedList<ItemStack> getHeldStacks() {
		return this.inventory;
	}

	@Override
	protected void setHeldStacks(DefaultedList<ItemStack> inventory) {
		this.inventory = inventory;
	}

	@Override
	protected ScreenHandler createScreenHandler(int syncId, PlayerInventory playerInventory) {
		return new CookingPotScreenHandler(syncId, playerInventory, this, this.properties);
	}

	@Override
	public int size() {
		return SIZE;
	}

	@Override
	public boolean isValid(int slot, ItemStack stack) {
		if (slot == OUTPUT_SLOT) {
			return false;
		}
		if (slot == BOWL_SLOT) {
			return stack.isOf(Items.BOWL);
		}
		return true;
	}

	@Override
	protected void readData(ReadView view) {
		super.readData(view);
		this.inventory = DefaultedList.ofSize(SIZE, ItemStack.EMPTY);
		Inventories.readData(view, this.inventory);
		this.progress = view.getInt("CookProgress", 0);
		this.maxProgress = view.getInt("CookTime", CookingPotRecipes.DEFAULT_COOK_TIME);
		this.chefLevel = view.getInt("ChefLevel", 0);
	}

	@Override
	protected void writeData(WriteView view) {
		super.writeData(view);
		Inventories.writeData(view, this.inventory);
		view.putInt("CookProgress", this.progress);
		view.putInt("CookTime", this.maxProgress);
		view.putInt("ChefLevel", this.chefLevel);
	}

	private List<ItemStack> ingredients() {
		return this.inventory.subList(0, INGREDIENT_SLOTS);
	}

	private boolean canOutput(ItemStack result) {
		ItemStack out = this.inventory.get(OUTPUT_SLOT);
		if (out.isEmpty()) {
			return true;
		}
		return ItemStack.areItemsAndComponentsEqual(out, result) && out.getCount() + result.getCount() <= out.getMaxCount();
	}

	public static void tick(World world, BlockPos pos, BlockState state, CookingPotBlockEntity pot) {
		if (!(world instanceof ServerWorld serverWorld)) {
			return;
		}
		boolean wasHeated = pot.heated;
		pot.heated = isHeated(world, pos);
		boolean dirty = wasHeated != pot.heated;

		Optional<CookingPotRecipe> recipe = CookingPotRecipes.find(pot.ingredients());
		ItemStack bowl = pot.inventory.get(BOWL_SLOT);
		if (recipe.isPresent() && bowl.isOf(Items.BOWL) && pot.canOutput(recipe.get().createResult())) {
			// Chef skill: -10% cooking time per level.
			pot.maxProgress = Math.max(20, Math.round(recipe.get().cookTime() * (1.0F - 0.1F * pot.chefLevel)));
			if (pot.heated) {
				pot.progress++;
				if (pot.progress >= pot.maxProgress) {
					pot.finishCooking(serverWorld, pos, recipe.get());
				}
				dirty = true;
			} else if (pot.progress > 0) {
				pot.progress = Math.max(0, pot.progress - 2);
				dirty = true;
			}
		} else if (pot.progress != 0) {
			pot.progress = 0;
			dirty = true;
		}

		if (dirty) {
			pot.markDirty();
		}
	}

	private void finishCooking(ServerWorld world, BlockPos pos, CookingPotRecipe recipe) {
		ItemStack result = recipe.createResult();
		recipe.consume(this.ingredients());
		this.inventory.get(BOWL_SLOT).decrement(1);
		ItemStack out = this.inventory.get(OUTPUT_SLOT);
		if (out.isEmpty()) {
			this.inventory.set(OUTPUT_SLOT, result);
		} else {
			out.increment(result.getCount());
		}
		// Chef skill: 5% per level chance of an extra dish (if there is room).
		ItemStack current = this.inventory.get(OUTPUT_SLOT);
		if (this.chefLevel > 0 && world.random.nextFloat() < 0.05F * this.chefLevel && current.getCount() < current.getMaxCount()) {
			current.increment(1);
		}
		this.progress = 0;
		world.playSound(null, pos, SoundEvents.BLOCK_BREWING_STAND_BREW, SoundCategory.BLOCKS, 0.6F, 1.2F);
	}
}
