package com.ultimatefarmers.client.screen;

import com.ultimatefarmers.UltimateFarmers;
import com.ultimatefarmers.screen.CookingPotScreenHandler;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.ingame.HandledScreen;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.MathHelper;

public class CookingPotScreen extends HandledScreen<CookingPotScreenHandler> {
	private static final Identifier TEXTURE = UltimateFarmers.id("textures/gui/container/cooking_pot.png");

	public CookingPotScreen(CookingPotScreenHandler handler, PlayerInventory inventory, Text title) {
		super(handler, inventory, title);
		this.backgroundWidth = 176;
		this.backgroundHeight = 166;
		this.playerInventoryTitleY = 72;
	}

	@Override
	protected void init() {
		super.init();
		this.titleX = (this.backgroundWidth - this.textRenderer.getWidth(this.title)) / 2;
	}

	@Override
	protected void drawBackground(DrawContext context, float deltaTicks, int mouseX, int mouseY) {
		int x = this.x;
		int y = this.y;
		context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, x, y, 0.0F, 0.0F, this.backgroundWidth, this.backgroundHeight, 256, 256);

		int progress = MathHelper.ceil(this.handler.getCookProgress() * 24.0F);
		if (progress > 0) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, x + 90, y + 34, 176.0F, 0.0F, progress, 17, 256, 256);
		}
		if (this.handler.isHeated()) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, x + 93, y + 54, 176.0F, 17.0F, 14, 14, 256, 256);
		}
	}

	@Override
	public void render(DrawContext context, int mouseX, int mouseY, float deltaTicks) {
		super.render(context, mouseX, mouseY, deltaTicks);
		int hx = this.x + 93;
		int hy = this.y + 54;
		if (mouseX >= hx && mouseX < hx + 14 && mouseY >= hy && mouseY < hy + 14) {
			context.drawTooltip(this.textRenderer, Text.translatable(this.handler.isHeated()
				? "container.ultimatefarmers.cooking_pot.heated"
				: "container.ultimatefarmers.cooking_pot.no_heat"), mouseX, mouseY);
		}
		this.drawMouseoverTooltip(context, mouseX, mouseY);
	}
}
