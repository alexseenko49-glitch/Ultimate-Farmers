package com.ultimatefarmers.network;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.skill.SkillData;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;

/** Server -> client: the player's current farming skill data. */
public record SyncSkillsPayload(SkillData data) implements CustomPayload {
	public static final CustomPayload.Id<SyncSkillsPayload> ID = new CustomPayload.Id<>(UltimateFarmers.id("sync_skills"));
	public static final PacketCodec<RegistryByteBuf, SyncSkillsPayload> CODEC =
		SkillData.PACKET_CODEC.xmap(SyncSkillsPayload::new, SyncSkillsPayload::data).cast();

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
