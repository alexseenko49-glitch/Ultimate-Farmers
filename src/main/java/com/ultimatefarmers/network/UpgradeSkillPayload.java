package com.ultimatefarmers.network;

import com.ultimatefarmers.UltimateFarmers;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;

/** Client -> server: request to upgrade the skill with the given ordinal. */
public record UpgradeSkillPayload(int skill) implements CustomPayload {
	public static final CustomPayload.Id<UpgradeSkillPayload> ID = new CustomPayload.Id<>(UltimateFarmers.id("upgrade_skill"));
	public static final PacketCodec<RegistryByteBuf, UpgradeSkillPayload> CODEC =
		PacketCodecs.VAR_INT.xmap(UpgradeSkillPayload::new, UpgradeSkillPayload::skill).cast();

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
