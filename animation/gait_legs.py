"""Four layered limbs, with a common contact plane for the two visible paws."""
import math

import numpy as np
from PIL import Image, ImageFilter
import gait_v2 as rig


def strengthen_edge(image, start, color):
    """Re-ink exposed fur outlines, fading the stroke out at the hip join."""
    pixels = np.array(image)
    alpha = image.getchannel('A')
    outer = np.asarray(alpha.filter(ImageFilter.MaxFilter(5)), dtype=float)
    inner = np.asarray(alpha.filter(ImageFilter.MinFilter(5)), dtype=float)
    fade = np.clip((rig.Y-start)/12, 0, 1)
    ring = np.clip((outer-inner)/255, 0, 1)*fade
    # Place a narrow line behind the artwork; do not replace the ankle leaf.
    line = np.zeros_like(pixels)
    line[:, :, :3] = color
    line[:, :, 3] = (outer*ring*.94).astype('uint8')
    result = Image.fromarray(line)
    result.alpha_composite(image)
    return result


NEAR_HIND = strengthen_edge(rig.hind, 338, (68, 52, 42))
FAR = strengthen_edge(rig.farhind, 338, (60, 48, 41))
# Each cross section marks a joint or a flex point in the approved drawing.
# Moving the hock, elbow, and paw separately preserves the leg's folds.
FORE_JOINTS = (318, 346, 382, 418, 452)
HIND_JOINTS = (296, 326, 356, 394, 440)
FAR_JOINTS = (329, 344, 361, 391, 419)


def step_curve(phase):
    # A little overlap at handover (two diagonal pairs) keeps at least one
    # near paw and one far paw down at every instant, not just key poses.
    support = .55
    t = phase % 1
    if t < support:
        return -1 + 2*t/support, 0
    swing = (t-support)/(1-support)
    return math.cos(math.pi*swing), math.sin(math.pi*swing)**1.5


def articulate(image, joints, sweep, lift, bob, far, hind, base_x=0):
    sole = joints[-1]
    target_y = 444 if far else 449
    # At 122 px display size the foot travels almost exactly twelve points
    # per 240 ms beat, cancelling the pet window's leftward motion in stance.
    travel = 51*sweep
    foot_dy = target_y - sole - 36*lift
    fraction = (np.array(joints)-joints[0])/(sole-joints[0])
    dx = fraction * travel
    dy = bob*(1-fraction) + foot_dy*fraction
    # Knee/hock or elbow/carpus flex and reach on opposite sides of the limb.
    # The shoulders keep their registration under the original torso.
    if hind:
        dx += lift*np.array([0., -15., 14., 13., 0.])
        dy += lift*np.array([0., -2., -9., -6., 0.])
    else:
        dx += lift*np.array([0., 9., 16., -8., 0.])
        dy += lift*np.array([0., -1., -5., -7., 0.])
    dx += base_x
    scan = np.arange(475)
    # The inverse mapping is exact at the joints and keeps the toe cap solid.
    src_y = np.interp(scan, np.array(joints)+dy, joints)
    root, tip = joints[0]+dy[0], sole+dy[-1]
    src_y[scan<root] = scan[scan<root]-dy[0]
    src_y[scan>tip] = scan[scan>tip]-dy[-1]
    x_shift = np.interp(src_y, joints, dx)
    def sx(x,y):
        return x - x_shift[min(474,y)]
    def sy(x,y):
        return src_y[min(474,y)]+(y==475)
    return rig.warp(image, sx, sy)


def legs(phase, bob):
    """Return far fore, far hind, near hind, near fore as RGBA 475×475 layers."""
    def leg(image, joints, offset, far, hind, base=0):
        sweep, lift = step_curve(phase-.25+offset)
        return articulate(image,joints,sweep,lift,bob,far,hind,base)
    return (leg(FAR,FAR_JOINTS,.53,True,False,-95),
            leg(FAR,FAR_JOINTS,.03,True,True,-1),
            leg(NEAR_HIND,HIND_JOINTS,.5,False,True),
            leg(rig.fore,FORE_JOINTS,0,False,False))
