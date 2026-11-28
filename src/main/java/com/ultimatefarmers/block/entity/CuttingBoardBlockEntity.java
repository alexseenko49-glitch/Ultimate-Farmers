package com.ultimatefarmers.block.entity;

import com.ultimatefarmers.registry.ModBlockEntities;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.network.listener.ClientPlayPacketListener;
import net.minecraft.network.packet.Packet;
import net.minecraft.network.packet.s2c.play.BlockEntityUpdateS2CPacket;
import net.minecraft.registry.RegistryWrapper;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.util.ItemScatterer;
import net.minecraft.util.math.BlockPos;

/** Holds a single item lying on the cutting board. */
public class CuttingBoardBlockEntity extends BlockEntity {
	private ItemStack stack = ItemStack.EMPTY;

	public CuttingBoardBlockEntity(BlockPos pos, BlockState state) {
		super(ModBlockEntities.CUTTING_BOARD, pos, state);
	}

	public ItemStack getStack() {
		return this.stack;
	}

	public boolean isEmpty() {
		return this.stack.isEmpty();
	}

	public void setStack(ItemStack stack) {
		this.stack = stack;
		this.sync();
	}

	public ItemStack removeStack() {
		ItemStack old = this.stack;
		this.stack = ItemStack.EMPTY;
		this.sync();
		return old;
	}

	private void sync() {
		this.markDirty();
		if (this.world != null) {
			this.world.updateListeners(this.pos, this.getCachedState(), this.getCachedState(), Block.NOTIFY_ALL);
		}
	}

	@Override
	protected void readData(ReadView view) {
		super.readData(view);
		this.stack = view.read("Item", ItemStack.CODEC).orElse(ItemStack.EMPTY);
	}

	@Override
	protected void writeData(WriteView view) {
		super.writeData(view);
		if (!this.stack.isEmpty()) {
			view.put("Item", ItemStack.CODEC, this.stack);
		}
	}

	@Override
	public Packet<ClientPlayPacketListener> toUpdatePacket() {
		return BlockEntityUpdateS2CPacket.create(this);
	}

	@Override
	public NbtCompound toInitialChunkDataNbt(RegistryWrapper.WrapperLookup registries) {
		return this.createNbt(registries);
	}

	@Override
	public void onBlockReplaced(BlockPos pos, BlockState oldState) {
		if (this.world != null && !this.stack.isEmpty()) {
			ItemScatterer.spawn(this.world, pos.getX(), pos.getY(), pos.getZ(), this.stack);
			this.stack = ItemStack.EMPTY;
		}
	}
}
