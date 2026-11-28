package com.ultimatefarmers.registry;

import com.ultimatefarmers.UltimateFarmers;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.text.Text;

public final class ModItemGroups {
	public static final ItemGroup ULTIMATE_FARMERS = Registry.register(
		Registries.ITEM_GROUP, UltimateFarmers.id("ultimate_farmers"),
		FabricItemGroup.builder()
			.icon(() -> new ItemStack(ModItems.TOMATO))
			.displayName(Text.translatable("itemGroup.ultimatefarmers.ultimate_farmers"))
			.entries((context, entries) -> {
				for (Item item : ModItems.ALL_ITEMS) {
					entries.add(item);
				}
			})
			.build()
	);

	private ModItemGroups() {
	}

	public static void init() {
	}
}
