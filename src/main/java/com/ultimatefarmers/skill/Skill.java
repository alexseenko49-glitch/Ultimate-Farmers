package com.ultimatefarmers.skill;

public enum Skill {
	GREEN_THUMB("green_thumb"),
	HARVESTER("harvester"),
	CHEF("chef");

	public static final int MAX_LEVEL = 5;

	private final String id;

	Skill(String id) {
		this.id = id;
	}

	public String id() {
		return this.id;
	}

	public String translationKey() {
		return "skill.ultimatefarmers." + this.id;
	}

	/** Skill points needed to go from {@code currentLevel} to the next level. */
	public static int upgradeCost(int currentLevel) {
		return currentLevel + 1;
	}

	public static Skill byIndex(int index) {
		Skill[] values = values();
		return index >= 0 && index < values.length ? values[index] : null;
	}
}
