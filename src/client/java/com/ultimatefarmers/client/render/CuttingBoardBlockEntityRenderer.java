package com.ultimatefarmers.client.render;

import com.ultimatefarmers.block.entity.CuttingBoardBlockEntity;
import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.block.entity.BlockEntityRenderer;
import net.minecraft.client.render.block.entity.BlockEntityRendererFactory;
import net.minecraft.client.render.command.ModelCommandRenderer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.ItemDisplayContext;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.Vec3d;
import org.jspecify.annotations.Nullable;

/** Renders the item lying flat on top of the cutting board. */
public class CuttingBoardBlockEntityRenderer implements BlockEntityRenderer<CuttingBoardBlockEntity, CuttingBoardRenderState> {
	private final ItemModelManager itemModelManager;

	public CuttingBoardBlockEntityRenderer(BlockEntityRendererFactory.Context ctx) {
		this.itemModelManager = ctx.itemModelManager();
	}

	@Override
	public CuttingBoardRenderState createRenderState() {
		return new CuttingBoardRenderState();
	}

	@Override
	public void updateRenderState(CuttingBoardBlockEntity board, CuttingBoardRenderState state, float tickProgress, Vec3d cameraPos,
		@Nullable ModelCommandRenderer.CrumblingOverlayCommand crumblingOverlay) {
		BlockEntityRenderer.super.updateRenderState(board, state, tickProgress, cameraPos, crumblingOverlay);
		this.itemModelManager.clearAndUpdate(state.item, board.getStack(), ItemDisplayContext.FIXED, board.getWorld(), null,
			(int) board.getPos().asLong());
	}

	@Override
	public void render(CuttingBoardRenderState state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		if (state.item.isEmpty()) {
			return;
		}
		matrices.push();
		matrices.translate(0.5F, 2.0F / 16.0F + 0.02F, 0.5F);
		matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(90.0F));
		matrices.scale(0.6F, 0.6F, 0.6F);
		state.item.render(matrices, queue, state.lightmapCoordinates, OverlayTexture.DEFAULT_UV, 0);
		matrices.pop();
	}
}
