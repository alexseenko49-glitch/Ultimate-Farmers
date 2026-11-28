package com.ultimatefarmers.skill;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.network.SyncSkillsPayload;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;

/** Server-side access to the persistent farming skill data attached to each player. */
public final class SkillManager {
	public static final AttachmentType<SkillData> SKILLS = AttachmentRegistry.create(
		UltimateFarmers.id("farming_skills"),
		builder -> builder
			.persistent(SkillData.CODEC)
			.initializer(() -> SkillData.DEFAULT)
			.copyOnDeath()
	);

	private SkillManager() {
	}

	public static void init() {
	}

	public static SkillData get(ServerPlayerEntity player) {
		SkillData data = player.getAttached(SKILLS);
		return data == null ? SkillData.DEFAULT : data;
	}

	public static void set(ServerPlayerEntity player, SkillData data) {
		player.setAttached(SKILLS, data);
		sync(player);
	}

	public static void sync(ServerPlayerEntity player) {
		if (ServerPlayNetworking.canSend(player, SyncSkillsPayload.ID)) {
			ServerPlayNetworking.send(player, new SyncSkillsPayload(get(player)));
		}
	}

	public static void addXp(ServerPlayerEntity player, int amount) {
		if (amount <= 0) {
			return;
		}
		SkillData before = get(player);
		SkillData after = before.addXp(amount);
		set(player, after);
		if (after.points() > before.points()) {
			player.sendMessage(Text.translatable("message.ultimatefarmers.skill_point", after.points()), true);
		}
	}

	/** Validates and performs a skill upgrade requested by the client. */
	public static void tryUpgrade(ServerPlayerEntity player, Skill skill) {
		SkillData data = get(player);
		int level = data.level(skill);
		int cost = Skill.upgradeCost(level);
		if (level >= Skill.MAX_LEVEL || data.points() < cost) {
			sync(player);
			return;
		}
		set(player, data.withLevel(skill, level + 1).withPoints(data.points() - cost));
	}

	/**
	 * Harvester skill: 8% chance per level to get extra items. Returns the number of extra items
	 * (equal to {@code base}, i.e. a doubled harvest) or 0.
	 */
	public static int rollHarvesterBonus(ServerPlayerEntity player, int base) {
		int level = get(player).level(Skill.HARVESTER);
		if (level > 0 && player.getRandom().nextFloat() < 0.08F * level) {
			return base;
		}
		return 0;
	}

	public static boolean rollHarvester(ServerPlayerEntity player) {
		int level = get(player).level(Skill.HARVESTER);
		return level > 0 && player.getRandom().nextFloat() < 0.08F * level;
	}
}
