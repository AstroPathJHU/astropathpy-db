"""build automatic annotations"""

import cv2
import numpy as np
import torch
from segment_anything import sam_model_registry
from segment_anything import SamPredictor

# import matplotlib.pyplot as plt


def get_signal_pixels(im_region, n_pixels, input_box):
    """
    gets n_pixels from an image region, im_region, and
    uses the coordinates of the bounding box, input_box
    to reference to the coordinates to the original image.
    Also returns a vector of 1s indicating signal points.

    Args:
        im_region: an image region
        n_pixels: number of pixel points to return
        input_box: the bounding box of the original image
    """
    #
    gaussian = cv2.GaussianBlur(im_region, (7, 7), 15)
    #
    h = im_region.shape[0]
    w = im_region.shape[1]
    g2 = gaussian.reshape(-1)
    value = int(np.floor(-0.2 * len(g2)))
    inds = np.argpartition(g2, value)[value:]
    ind = np.random.choice(inds, n_pixels)
    rows, columns, *_ = np.unravel_index(ind, (h, w))
    #
    # fig, ax = plt.subplots(1,1,figsize=(16,16))
    # plt.imshow(Gaussian, cmap = 'gray')
    # plt.scatter(columns, rows, color = 'blue')
    #
    input_points = np.transpose(
        np.array(
            [columns + np.array(input_box[0]), rows + np.array(input_box[1])]
        ),
        (1, 0),
    )
    input_labels = np.ones(len(columns))
    #
    return (input_points, input_labels)


def empty_input_vector(num, device="cuda"):
    """
    create an empty input vector for sam

    Args:
        n: the size of the input vector
        device: the device to run on
    """
    input_boxes = torch.empty(size=(num, 4), device=device)
    input_points_t = torch.empty(size=(num, 5, 2), device=device)
    input_labels_t = torch.empty(size=(num, 5), device=device)
    #
    return input_boxes, input_labels_t, input_points_t


def define_sam_batchinputs(img, gdf_bb, device="cuda"):
    """
    define the sam model batch inputs for an image ImgFull provided
    a geoseries contain envelope (bounding box) regions of the image

    # https://github.com/facebookresearch/segment-anything/blob/main/notebooks/predictor_example.ipynb
    """
    input_vector = empty_input_vector(len(gdf_bb), device=device)
    cnt = 0
    #
    for g in gdf_bb.geometry:
        xx, yy = g.exterior.coords.xy
        x = xx.tolist()
        y = yy.tolist()
        box = [int(a) for a in (x[0:2] + y[1:3])]
        input_box = torch.tensor([box[0], box[2], box[1], box[3]])
        im_region = img[box[2] : (box[3] + 1), box[0] : (box[1] + 1)]
        input_vector[0][cnt] = input_box
        input_points, input_labels = get_signal_pixels(im_region, 5, input_box)
        input_vector[2][cnt] = torch.tensor(input_points)
        input_vector[1][cnt] = torch.tensor(input_labels)
        cnt += 1

    return input_vector[0], input_vector[1], input_vector[2]


def get_sam_model(
    sam_checkpoint="//bk06/D$/ben_bki06/sam_vit_h_4b8939.pth",
    model_type="vit_h",
    device="cuda",
):
    """
    get the same model to use for the prediction
    """
    #
    sam = sam_model_registry[model_type](checkpoint=sam_checkpoint)
    sam.to(device=device)
    predictor = SamPredictor(sam)
    #
    return sam, predictor


def set_sam_image(predictor, img):
    """
    set the image to predict on
    """
    img = (img * 256).astype("uint8")
    predictor.set_image(img)
    return predictor


def run_sam_predictor(
    predictor, img, input_boxes, input_points_t, input_labels_t
):
    """
    run the sam predictor on the image with the inputs
    """
    #
    transformed_boxes = predictor.transform.apply_boxes_torch(
        input_boxes, img.shape[:2]
    )
    point_coords = predictor.transform.apply_coords_torch(
        input_points_t, img.shape[:2]
    )
    coords_torch = torch.as_tensor(
        point_coords, dtype=torch.float, device=predictor.device
    )
    labels_torch = torch.as_tensor(
        input_labels_t, dtype=torch.int, device=predictor.device
    )
    coords_torch, labels_torch = coords_torch[None, :, :], labels_torch[None, :]
    masks, _, _ = predictor.predict_torch(
        point_coords=point_coords,
        point_labels=input_labels_t,
        boxes=transformed_boxes,
        multimask_output=False,
    )
    #
    return masks


def get_sam_masks(
    prediction_image, gdf_bb, signal_image=None, sam=None, predictor=None
):
    """
    run sam over an image to get predicted masks on bounding box regions

    Args:
        prediction_image: the image to predict masks on
        gdf_bb: a geopandas object with an envelope (bounding box) of image
            regions
        signal_image: the image to get signal points from
        sam: sam model (if one not provided will create one)
        predictor: the sam predictor (if one not provided will create one)
    """
    #
    if sam is None:
        sam, predictor = get_sam_model()
    #
    if signal_image is None:
        signal_image = prediction_image[:, :, 0]
    #
    input_boxes, input_labels_t, input_points_t = define_sam_batchinputs(
        signal_image, gdf_bb
    )
    #
    predictor = set_sam_image(predictor, prediction_image)
    #
    masks = run_sam_predictor(
        predictor, prediction_image, input_boxes, input_points_t, input_labels_t
    )
    #
    return masks


#
# def auto_mask_figure(s, im, tanno, ganno, gdf_e, gdf_bb, masks):
#    """
#    show the output comparison figure
#    """
#    #
#    fig, ax = plt.subplots(2, 2, figsize=(16, 16))
#    #
#    s.im = im
#    s.show_image(ax[0, 0], main=True, title=f"sampleid: {s.sampleid}")
#    #
#    s.show_annos(tanno, ax[0, 1])
#    s.show_annos(
#        ganno,
#        ax[0, 1],
#        edgecolor="blue",
#        title=f"sampleid: {s.sampleid} - Hand Annotations",
#    )
#    #
#    s.show_geoms(gdf_e, ax[1, 0])
#    s.show_geoms(
#        gdf_bb,
#        ax[1, 0],
#        title=f"sampleid: {s.sampleid} - Autodetect Tissue & BB",
#    )
#    #
#    s.show_geoms(masks, ax[1, 1], title=f"sampleid: {s.sampleid} -
#       SAM prediction")
#    #
#    return fig, ax
# """
#
# def sam_mask_to_geom(self, masks):
#    """
#    convert the sam output mask to a geometry
#    """
#    #
#    g_table = geopandas.GeoDataFrame(columns=["geometry"],
#    geometry="geometry")
#    for mask in masks:
#        output = self.size_filter(mask.cpu().numpy()[0], 500)
#        b = self.mask_to_geom(output)
#        g_table = pandas.concat([g_table, b])
#    #
#    g_table.index = range(0, len(g_table))
#    return g_table
