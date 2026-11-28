package com.ultimatefarmers.client;

import com.ultimatefarmers.skill.SkillData;

/** Last farming skill data received from the server. */
public final class ClientSkillState {
	private static SkillData data = SkillData.DEFAULT;

	private ClientSkillState() {
	}

	public static SkillData get() {
		return data;
	}

	public static void set(SkillData newData) {
		data = newData;
	}
}
