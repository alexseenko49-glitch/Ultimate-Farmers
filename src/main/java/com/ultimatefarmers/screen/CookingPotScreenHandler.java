package com.ultimatefarmers.screen;

import com.ultimatefarmers.block.entity.CookingPotBlockEntity;
import com.ultimatefarmers.cooking.CookingPotRecipes;
import com.ultimatefarmers.registry.ModScreenHandlers;
import com.ultimatefarmers.skill.SkillManager;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.Inventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.screen.ArrayPropertyDelegate;
import net.minecraft.screen.PropertyDelegate;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.slot.Slot;
import net.minecraft.server.network.ServerPlayerEntity;

public class CookingPotScreenHandler extends ScreenHandler {
	private static final int POT_SLOTS = CookingPotBlockEntity.SIZE;
	private static final int PLAYER_START = POT_SLOTS;
	private static final int HOTBAR_START = PLAYER_START + 27;
	private static final int PLAYER_END = HOTBAR_START + 9;

	private final Inventory inventory;
	private final PropertyDelegate properties;

	/** Client-side constructor. */
	public CookingPotScreenHandler(int syncId, PlayerInventory playerInventory) {
		this(syncId, playerInventory, new SimpleInventory(POT_SLOTS), new ArrayPropertyDelegate(3));
	}

	public CookingPotScreenHandler(int syncId, PlayerInventory playerInventory, Inventory inventory, PropertyDelegate properties) {
		super(ModScreenHandlers.COOKING_POT, syncId);
		checkSize(inventory, POT_SLOTS);
		checkDataCount(properties, 3);
		this.inventory = inventory;
		this.properties = properties;
		inventory.onOpen(playerInventory.player);

		// 6 ingredient slots in a 3x2 grid (frames at x = 29/47/65, y = 16/34 -> item at +1).
		for (int row = 0; row < 2; row++) {
			for (int col = 0; col < 3; col++) {
				this.addSlot(new Slot(inventory, col + row * 3, 30 + col * 18, 17 + row * 18));
			}
		}
		// Bowl slot (frame at 47,56).
		this.addSlot(new Slot(inventory, CookingPotBlockEntity.BOWL_SLOT, 48, 57) {
			@Override
			public boolean canInsert(ItemStack stack) {
				return stack.isOf(Items.BOWL);
			}
		});
		// Output slot (big frame at 119,30; item at 124,35).
		this.addSlot(new OutputSlot(playerInventory.player, inventory, CookingPotBlockEntity.OUTPUT_SLOT, 124, 35));

		this.addPlayerSlots(playerInventory, 8, 84);
		this.addProperties(properties);
	}

	public int getProgress() {
		return this.properties.get(0);
	}

	public int getMaxProgress() {
		return this.properties.get(1);
	}

	public boolean isHeated() {
		return this.properties.get(2) != 0;
	}

	public float getCookProgress() {
		int max = this.getMaxProgress();
		return max <= 0 ? 0.0F : Math.min(1.0F, (float) this.getProgress() / max);
	}

	@Override
	public boolean canUse(PlayerEntity player) {
		return this.inventory.canPlayerUse(player);
	}

	@Override
	public void onClosed(PlayerEntity player) {
		super.onClosed(player);
		this.inventory.onClose(player);
	}

	@Override
	public ItemStack quickMove(PlayerEntity player, int index) {
		ItemStack result = ItemStack.EMPTY;
		Slot slot = this.slots.get(index);
		if (slot == null || !slot.hasStack()) {
			return result;
		}
		ItemStack stack = slot.getStack();
		result = stack.copy();

		if (index == CookingPotBlockEntity.OUTPUT_SLOT) {
			if (!this.insertItem(stack, PLAYER_START, PLAYER_END, true)) {
				return ItemStack.EMPTY;
			}
			slot.onQuickTransfer(stack, result);
		} else if (index < POT_SLOTS) {
			if (!this.insertItem(stack, PLAYER_START, PLAYER_END, false)) {
				return ItemStack.EMPTY;
			}
		} else {
			boolean moved = false;
			if (stack.isOf(Items.BOWL)) {
				moved = this.insertItem(stack, CookingPotBlockEntity.BOWL_SLOT, CookingPotBlockEntity.BOWL_SLOT + 1, false);
			} else if (CookingPotRecipes.isIngredient(stack)) {
				moved = this.insertItem(stack, 0, CookingPotBlockEntity.INGREDIENT_SLOTS, false);
			}
			if (!moved) {
				if (index < HOTBAR_START) {
					if (!this.insertItem(stack, HOTBAR_START, PLAYER_END, false)) {
						return ItemStack.EMPTY;
					}
				} else if (!this.insertItem(stack, PLAYER_START, HOTBAR_START, false)) {
					return ItemStack.EMPTY;
				}
			}
		}

		if (stack.isEmpty()) {
			slot.setStack(ItemStack.EMPTY);
		} else {
			slot.markDirty();
		}
		if (stack.getCount() == result.getCount()) {
			return ItemStack.EMPTY;
		}
		slot.onTakeItem(player, stack);
		return result;
	}

	/** Output slot: cannot insert; taking dishes awards farming XP (one per dish). */
	private static class OutputSlot extends Slot {
		private final PlayerEntity player;
		private int amount;

		OutputSlot(PlayerEntity player, Inventory inventory, int index, int x, int y) {
			super(inventory, index, x, y);
			this.player = player;
		}

		@Override
		public boolean canInsert(ItemStack stack) {
			return false;
		}

		@Override
		public ItemStack takeStack(int amount) {
			if (this.hasStack()) {
				this.amount += Math.min(amount, this.getStack().getCount());
			}
			return super.takeStack(amount);
		}

		@Override
		public void onTakeItem(PlayerEntity player, ItemStack stack) {
			this.onCrafted(stack);
			super.onTakeItem(player, stack);
		}

		@Override
		protected void onCrafted(ItemStack stack, int amount) {
			this.amount += amount;
			this.onCrafted(stack);
		}

		@Override
		protected void onCrafted(ItemStack stack) {
			if (this.amount > 0 && this.player instanceof ServerPlayerEntity serverPlayer) {
				SkillManager.addXp(serverPlayer, 2 * this.amount);
			}
			this.amount = 0;
		}
	}
}
