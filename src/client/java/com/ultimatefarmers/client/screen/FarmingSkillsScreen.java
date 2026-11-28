package com.ultimatefarmers.client.screen;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.client.ClientSkillState;
import com.ultimatefarmers.network.UpgradeSkillPayload;
import com.ultimatefarmers.skill.Skill;
import com.ultimatefarmers.skill.SkillData;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.Click;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

/** Farming skills menu (default key: K). */
public class FarmingSkillsScreen extends Screen {
	private static final Identifier TEXTURE = UltimateFarmers.id("textures/gui/farming_skills.png");
	private static final int WIDTH = 230;
	private static final int HEIGHT = 200;
	private static final int ROW_X = 15;
	private static final int ROW_Y = 56;
	private static final int ROW_SPACING = 44;
	private static final int BUTTON_X = 176;
	private static final int BUTTON_Y = 2;
	private static final int TEXT_COLOR = 0xFF3F2A14;
	private static final int DESC_COLOR = 0xFF6B5532;

	private int left;
	private int top;

	public FarmingSkillsScreen() {
		super(Text.translatable("screen.ultimatefarmers.skills.title"));
	}

	@Override
	protected void init() {
		super.init();
		this.left = (this.width - WIDTH) / 2;
		this.top = (this.height - HEIGHT) / 2;
	}

	@Override
	public boolean shouldPause() {
		return false;
	}

	@Override
	public void renderBackground(DrawContext context, int mouseX, int mouseY, float deltaTicks) {
		super.renderBackground(context, mouseX, mouseY, deltaTicks);
		context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, this.left, this.top, 0.0F, 0.0F, WIDTH, HEIGHT, 256, 256);
	}

	@Override
	public void render(DrawContext context, int mouseX, int mouseY, float deltaTicks) {
		super.render(context, mouseX, mouseY, deltaTicks);
		SkillData data = ClientSkillState.get();
		int x = this.left;
		int y = this.top;

		context.drawText(this.textRenderer, this.title, x + (WIDTH - this.textRenderer.getWidth(this.title)) / 2, y + 8, TEXT_COLOR, false);
		context.drawText(this.textRenderer, Text.translatable("screen.ultimatefarmers.skills.points", data.points()), x + ROW_X, y + 24, TEXT_COLOR, false);
		context.drawText(this.textRenderer, Text.translatable("screen.ultimatefarmers.skills.xp", data.xp(), SkillData.XP_PER_POINT),
			x + ROW_X, y + 37, TEXT_COLOR, false);
		drawBar(context, x + 115, y + 37, (float) data.xp() / SkillData.XP_PER_POINT);

		Text tooltip = null;
		Skill[] skills = Skill.values();
		for (int i = 0; i < skills.length; i++) {
			Skill skill = skills[i];
			int rx = x + ROW_X;
			int ry = y + ROW_Y + i * ROW_SPACING;
			int level = data.level(skill);
			int cost = Skill.upgradeCost(level);
			boolean maxed = level >= Skill.MAX_LEVEL;
			boolean canUpgrade = !maxed && data.points() >= cost;

			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, rx, ry, 0.0F, 200.0F, 200, 24, 256, 256);
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, rx + 4, ry + 4, 16.0F * i, 240.0F, 16, 16, 256, 256);
			context.drawText(this.textRenderer, Text.translatable(skill.translationKey()), rx + 24, ry + 4, TEXT_COLOR, false);
			drawBar(context, rx + 24, ry + 14, (float) level / Skill.MAX_LEVEL);
			context.drawText(this.textRenderer, Text.literal(level + "/" + Skill.MAX_LEVEL), rx + 128, ry + 14, TEXT_COLOR, false);
			Text costText = maxed
				? Text.translatable("screen.ultimatefarmers.skills.max")
				: Text.translatable("screen.ultimatefarmers.skills.cost", cost);
			context.drawText(this.textRenderer, costText, rx + BUTTON_X - 4 - this.textRenderer.getWidth(costText), ry + 4, TEXT_COLOR, false);

			int bx = rx + BUTTON_X;
			int by = ry + BUTTON_Y;
			boolean hovered = isInside(mouseX, mouseY, bx, by, 20, 20);
			float u;
			float v;
			if (!canUpgrade) {
				u = 200.0F;
				v = 220.0F;
			} else if (hovered) {
				u = 220.0F;
				v = 200.0F;
			} else {
				u = 200.0F;
				v = 200.0F;
			}
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, bx, by, u, v, 20, 20, 256, 256);

			context.drawText(this.textRenderer, Text.translatable(skill.translationKey() + ".desc"), rx + 2, ry + 27, DESC_COLOR, false);

			if (hovered) {
				tooltip = maxed
					? Text.translatable("screen.ultimatefarmers.skills.max")
					: canUpgrade
						? Text.translatable("screen.ultimatefarmers.skills.upgrade", cost)
						: Text.translatable("screen.ultimatefarmers.skills.not_enough", cost);
			} else if (isInside(mouseX, mouseY, rx, ry, 170, 24)) {
				tooltip = Text.translatable(skill.translationKey() + ".effect", effectValue(skill, level));
			}
		}

		if (tooltip != null) {
			context.drawTooltip(this.textRenderer, tooltip, mouseX, mouseY);
		}
	}

	private static String effectValue(Skill skill, int level) {
		return switch (skill) {
			case GREEN_THUMB -> String.valueOf(3 * level);
			case HARVESTER -> (8 * level) + "%";
			case CHEF -> "-" + (10 * level) + "% / " + (5 * level) + "%";
		};
	}

	private void drawBar(DrawContext context, int x, int y, float fraction) {
		context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, x, y, 0.0F, 224.0F, 100, 8, 256, 256);
		int filled = Math.round(Math.max(0.0F, Math.min(1.0F, fraction)) * 100);
		if (filled > 0) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, x, y, 100.0F, 224.0F, filled, 8, 256, 256);
		}
	}

	private static boolean isInside(double mx, double my, int x, int y, int w, int h) {
		return mx >= x && mx < x + w && my >= y && my < y + h;
	}

	@Override
	public boolean mouseClicked(Click click, boolean doubled) {
		if (click.button() == 0) {
			SkillData data = ClientSkillState.get();
			Skill[] skills = Skill.values();
			for (int i = 0; i < skills.length; i++) {
				int bx = this.left + ROW_X + BUTTON_X;
				int by = this.top + ROW_Y + i * ROW_SPACING + BUTTON_Y;
				if (isInside(click.x(), click.y(), bx, by, 20, 20)) {
					int level = data.level(skills[i]);
					if (level < Skill.MAX_LEVEL && data.points() >= Skill.upgradeCost(level)) {
						ClientPlayNetworking.send(new UpgradeSkillPayload(i));
						if (this.client != null) {
							this.client.getSoundManager().play(PositionedSoundInstance.ui(SoundEvents.UI_BUTTON_CLICK, 1.0F));
						}
					}
					return true;
				}
			}
		}
		return super.mouseClicked(click, doubled);
	}
}
