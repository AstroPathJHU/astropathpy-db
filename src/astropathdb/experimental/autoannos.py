"""build automatic annotations."""

import cv2
import geopandas as gpd
import numpy as np
import torch
from segment_anything import SamPredictor, sam_model_registry
from segment_anything.predictor import Sam


def get_signal_pixels(
    im_region: np.ndarray, n_pixels: int, input_box: list[int]
) -> tuple[np.ndarray, np.ndarray]:
    """Gets n_pixels from an image region, im_region.

    The image region is processed to find the most significant pixels.
    and uses the coordinates of the bounding box, input_box to reference
    to the coordinates to the original image. Also returns a vector of 1s
    indicating signal points.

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
    rng = np.random.default_rng()
    ind = rng.choice(inds, n_pixels)
    rows, columns, *_ = np.unravel_index(ind, (h, w))
    #
    input_points = np.transpose(
        np.array([columns + np.array(input_box[0]), rows + np.array(input_box[1])]),
        (1, 0),
    )
    input_labels = np.ones(len(columns))
    #
    return (input_points, input_labels)


def empty_input_vector(
    num: int, device: str = "cuda"
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Create an empty input vector for sam.

    Args:
        num: the size of the input vector
        device: the device to run on
    """
    input_boxes = torch.empty(size=(num, 4), device=device)
    input_points_t = torch.empty(size=(num, 5, 2), device=device)
    input_labels_t = torch.empty(size=(num, 5), device=device)
    #
    return input_boxes, input_labels_t, input_points_t


def define_sam_batchinputs(
    img: np.ndarray, gdf_bb: gpd.GeoDataFrame, device: str = "cuda"
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Define the sam model batch inputs for an image ImgFull.

    provided a geoseries contain envelope (bounding box) regions of the image.

    # https://github.com/facebookresearch/segment-anything/blob/main/notebooks/predictor_example.ipynb
    """
    input_vector = empty_input_vector(len(gdf_bb), device=device)
    #
    for cnt, g in enumerate(gdf_bb.geometry):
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

    return input_vector[0], input_vector[1], input_vector[2]


def get_sam_model(
    sam_checkpoint: str = "//bk06/D$/ben_bki06/sam_vit_h_4b8939.pth",
    model_type: str = "vit_h",
    device: str = "cuda",
) -> tuple[Sam, SamPredictor]:
    """Get the same model to use for the prediction."""
    #
    sam = sam_model_registry[model_type](checkpoint=sam_checkpoint)
    sam.to(device=device)
    predictor = SamPredictor(sam)
    #
    return sam, predictor


def set_sam_image(predictor: SamPredictor, img: np.ndarray) -> SamPredictor:
    """Set the image to predict on."""
    img = (img * 256).astype("uint8")
    predictor.set_image(img)
    return predictor


def run_sam_predictor(
    predictor: SamPredictor,
    img: np.ndarray,
    input_boxes: torch.Tensor,
    input_points_t: torch.Tensor,
    input_labels_t: torch.Tensor,
) -> torch.Tensor:
    """Run the sam predictor on the image with the inputs."""
    #
    transformed_boxes = predictor.transform.apply_boxes_torch(input_boxes, img.shape[:2])
    point_coords = predictor.transform.apply_coords_torch(input_points_t, img.shape[:2])
    coords_torch = torch.as_tensor(point_coords, dtype=torch.float, device=predictor.device)
    labels_torch = torch.as_tensor(input_labels_t, dtype=torch.int, device=predictor.device)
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
    prediction_image: np.ndarray,
    gdf_bb: gpd.GeoDataFrame,
    signal_image: np.ndarray = None,
    sam: Sam = None,
    predictor: SamPredictor = None,
) -> torch.Tensor:
    """Run sam over an image to get predicted masks on bounding box regions.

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
    input_boxes, input_labels_t, input_points_t = define_sam_batchinputs(signal_image, gdf_bb)
    #
    predictor = set_sam_image(predictor, prediction_image)
    #
    return run_sam_predictor(
        predictor, prediction_image, input_boxes, input_points_t, input_labels_t
    )
