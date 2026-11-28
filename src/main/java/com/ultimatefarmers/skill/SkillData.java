package com.ultimatefarmers.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;

/**
 * Immutable per-player farming skill data.
 *
 * @param xp      farming XP collected towards the next skill point (0 .. XP_PER_POINT-1)
 * @param points  unspent skill points
 * @param greenThumb level of the Green Thumb skill
 * @param harvester  level of the Harvester skill
 * @param chef       level of the Chef skill
 */
public record SkillData(int xp, int points, int greenThumb, int harvester, int chef) {
	public static final int XP_PER_POINT = 10;
	public static final SkillData DEFAULT = new SkillData(0, 0, 0, 0, 0);

	public static final Codec<SkillData> CODEC = RecordCodecBuilder.create(instance -> instance.group(
		Codec.INT.optionalFieldOf("xp", 0).forGetter(SkillData::xp),
		Codec.INT.optionalFieldOf("points", 0).forGetter(SkillData::points),
		Codec.INT.optionalFieldOf("green_thumb", 0).forGetter(SkillData::greenThumb),
		Codec.INT.optionalFieldOf("harvester", 0).forGetter(SkillData::harvester),
		Codec.INT.optionalFieldOf("chef", 0).forGetter(SkillData::chef)
	).apply(instance, SkillData::new));

	public static final PacketCodec<ByteBuf, SkillData> PACKET_CODEC = PacketCodec.tuple(
		PacketCodecs.VAR_INT, SkillData::xp,
		PacketCodecs.VAR_INT, SkillData::points,
		PacketCodecs.VAR_INT, SkillData::greenThumb,
		PacketCodecs.VAR_INT, SkillData::harvester,
		PacketCodecs.VAR_INT, SkillData::chef,
		SkillData::new
	);

	public int level(Skill skill) {
		return switch (skill) {
			case GREEN_THUMB -> this.greenThumb;
			case HARVESTER -> this.harvester;
			case CHEF -> this.chef;
		};
	}

	public SkillData withLevel(Skill skill, int level) {
		return switch (skill) {
			case GREEN_THUMB -> new SkillData(this.xp, this.points, level, this.harvester, this.chef);
			case HARVESTER -> new SkillData(this.xp, this.points, this.greenThumb, level, this.chef);
			case CHEF -> new SkillData(this.xp, this.points, this.greenThumb, this.harvester, level);
		};
	}

	public SkillData withPoints(int points) {
		return new SkillData(this.xp, points, this.greenThumb, this.harvester, this.chef);
	}

	/** Adds farming XP, converting every {@link #XP_PER_POINT} XP into one skill point. */
	public SkillData addXp(int amount) {
		int total = this.xp + amount;
		return new SkillData(total % XP_PER_POINT, this.points + total / XP_PER_POINT, this.greenThumb, this.harvester, this.chef);
	}
}
