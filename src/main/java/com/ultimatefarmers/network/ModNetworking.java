package com.ultimatefarmers.network;

import com.ultimatefarmers.skill.Skill;
import com.ultimatefarmers.skill.SkillManager;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

public final class ModNetworking {
	private ModNetworking() {
	}

	public static void init() {
		PayloadTypeRegistry.playS2C().register(SyncSkillsPayload.ID, SyncSkillsPayload.CODEC);
		PayloadTypeRegistry.playC2S().register(UpgradeSkillPayload.ID, UpgradeSkillPayload.CODEC);

		ServerPlayNetworking.registerGlobalReceiver(UpgradeSkillPayload.ID, (payload, context) -> {
			Skill skill = Skill.byIndex(payload.skill());
			if (skill != null) {
				SkillManager.tryUpgrade(context.player(), skill);
			}
		});

		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> SkillManager.sync(handler.player));
	}
}
