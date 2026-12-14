"""Pose the MPFB game-engine rig with rotations given in armature space.

Each bone gets a total rotation T (quaternion, armature space, about its own
head) relative to the rest pose; basis = Mc^-1 * Tparent^-1 * Tc * Mc.
Character faces -Y, its left is +X, up is +Z.  Angles in degrees.
Animations: idle (6), walk (8), examine (6), talk (6), notes (6).
"""
import math

from mathutils import Quaternion, Vector

ANIMS = [("idle", 6), ("walk", 8), ("examine", 6), ("talk", 6), ("notes", 6)]
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def q(axis, deg):
    return Quaternion(axis, math.radians(deg))


def fwd(deg):      # swing a hanging limb forward (toward -Y) about the lateral axis
    return q(X, -deg)


def lean(deg):     # tip an upward bone (spine, neck) forward
    return q(X, deg)


class Poser:
    def __init__(self, rig):
        self.rig = rig
        self.pb = rig.pose.bones
        self.M = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
        # rest arm directions -> hanging, slightly out from the body
        self.down, self.fore = {}, {}
        for s, out in (("l", 1), ("r", -1)):
            b = rig.data.bones[f"upperarm_{s}"]
            r = (b.tail_local - b.head_local).normalized()
            self.down[s] = r.rotation_difference(Vector((0.13 * out, 0.02, -1)).normalized())
            f = rig.data.bones[f"lowerarm_{s}"]
            self.fore[s] = (f.tail_local - f.head_local).normalized().rotation_difference(
                Vector((0.1 * out, 0.0, -1)).normalized())
        self.root_z = 0.0

    def apply(self, T, drop=0.0, shift=(0, 0)):
        for pb in self.pb:
            pb.rotation_mode = "QUATERNION"
            pb.location = (0, 0, 0)
        total = {}
        for b in self.rig.data.bones:          # parents come before children
            tp = total.get(b.parent.name, Quaternion()) if b.parent else Quaternion()
            tc = T.get(b.name, tp)
            total[b.name] = tc
            Mc = self.M[b.name]
            self.pb[b.name].rotation_quaternion = Mc.inverted() @ tp.inverted() @ tc @ Mc
        # body drop / shift: move the pelvis in armature space
        pel = self.rig.data.bones["pelvis"]
        Mp = pel.matrix_local.to_3x3()
        self.pb["pelvis"].location = Mp.inverted() @ Vector((shift[0], shift[1], -drop))

    # ------------------------------------------------------------------
    def pose(self, anim, i, n):
        t = i / n
        s = math.sin(2 * math.pi * t)
        T, drop, shift = {}, 0.0, (0, 0)
        arm = {"l": self.down["l"], "r": self.down["r"]}
        fore = self.fore
        spine = Quaternion()
        if anim == "idle":
            br = math.sin(2 * math.pi * t)
            spine = lean(1.5 + 1.2 * br)
            T["spine_03"] = spine @ q(X, 0)
            T["neck_01"] = spine @ lean(-1.0 * br)
            for side, out in (("l", 1), ("r", -1)):
                T[f"upperarm_{side}"] = spine @ q(Y, out * 1.5 * br) @ fwd(3) @ arm[side]
                T[f"lowerarm_{side}"] = spine @ fwd(14) @ fore[side]
            drop = 0.004 * (1 - br) / 2
        elif anim == "walk":
            a = 26 * s
            T["pelvis"] = q(Z, 4 * s)
            spine = q(Z, -7 * s) @ lean(4)
            T["spine_01"] = q(Z, 4 * s)
            T["spine_02"] = spine
            for side, sg in (("l", 1), ("r", -1)):
                sw = sg * a
                T[f"thigh_{side}"] = fwd(sw)
                # knee bends when the leg passes under / trails behind
                knee = 6 + 38 * max(0.0, math.sin(2 * math.pi * t + (0 if sg > 0 else math.pi) - math.pi * 0.35)) ** 1.5
                T[f"calf_{side}"] = fwd(sw - knee)
                T[f"foot_{side}"] = fwd(sw - knee + max(0, sw) * 0.4)
                T[f"upperarm_{side}"] = spine @ fwd(-sw * 0.8) @ arm[side]
                T[f"lowerarm_{side}"] = spine @ fwd(-sw * 0.8 + 16 + 10 * max(0, -sg * s)) @ fore[side]
            drop = 0.022 * (1 - abs(math.cos(2 * math.pi * t)))
            # hips sway over the planted leg (left plants at t=.25, mid-stance at t=.5)
            shift = (-0.02 * math.cos(2 * math.pi * t), 0)
            T["pelvis"] = q(Z, 4 * s) @ q(Y, 3 * math.cos(2 * math.pi * t))
        elif anim == "examine":    # crouch down, reach toward the ground, look
            k = min(1.0, i / 2.5)
            k = k * k * (3 - 2 * k)
            a = 58 * k
            L = 0.43
            drop = 2 * L * (1 - math.cos(math.radians(a))) * 0.92
            spine = lean(30 * k)
            T["spine_01"] = lean(10 * k)
            T["spine_02"] = spine
            T["neck_01"] = spine @ lean(15 * k)
            for side, sg in (("l", 1), ("r", -1)):
                lead = 1.0 if side == "r" else 0.55
                T[f"thigh_{side}"] = q(Y, sg * 6 * k) @ fwd(a * lead + 12 * k * (1 - lead))
                T[f"calf_{side}"] = fwd(a * lead - 2 * a * lead + (12 - 60) * k * (1 - lead))
                T[f"foot_{side}"] = fwd(0)
            reach = 0 if i < 3 else 6 * math.sin((i - 3) / 3 * math.pi)
            T["upperarm_r"] = spine @ fwd(55 * k + reach) @ arm["r"]
            T["lowerarm_r"] = spine @ fwd(70 * k + reach) @ fore["r"]
            T["upperarm_l"] = spine @ fwd(20 * k) @ q(Y, 10 * k) @ arm["l"]
            T["lowerarm_l"] = spine @ fwd(80 * k) @ q(Y, 10 * k) @ fore["l"]
        elif anim == "talk":       # open-hand gesture with the right arm, small nod
            g = math.sin(2 * math.pi * t)
            spine = lean(2) @ q(Z, 3 * g)
            T["spine_02"] = spine
            T["neck_01"] = spine @ lean(4 + 5 * max(0, g))
            T["upperarm_r"] = spine @ q(Z, -15) @ fwd(28 + 10 * g) @ arm["r"]
            T["lowerarm_r"] = spine @ q(Z, -15) @ fwd(95 + 15 * g) @ fore["r"]
            T["hand_r"] = spine @ q(Z, -15) @ fwd(95 + 15 * g) @ q(Y, -40) @ fore["r"]
            T["upperarm_l"] = spine @ fwd(4) @ arm["l"]
            T["lowerarm_l"] = spine @ fwd(18) @ fore["l"]
        elif anim == "notes":      # notebook in the left hand, writing with the right, head down
            w = math.sin(4 * math.pi * t)
            spine = lean(4)
            T["spine_02"] = spine
            T["neck_01"] = spine @ lean(24)
            T["upperarm_l"] = spine @ q(Z, -12) @ fwd(25) @ arm["l"]
            T["lowerarm_l"] = spine @ q(Z, -55) @ fwd(95) @ fore["l"]
            T["upperarm_r"] = spine @ q(Z, 12) @ fwd(27 + 2 * w) @ arm["r"]
            T["lowerarm_r"] = spine @ q(Z, 50 + 4 * w) @ fwd(92) @ fore["r"]
        # the MPFB rest pose stands with the feet 41 cm apart: bring the legs in.
        # Walking puts the feet near the centre line; standing, about a fist apart.
        ad = {"walk": 8.5}.get(anim, 4.5)
        for side, sg in (("l", 1), ("r", -1)):
            R = q(Y, sg * ad)
            T[f"thigh_{side}"] = R @ T.get(f"thigh_{side}", T.get("pelvis", Quaternion()))
            for b in (f"calf_{side}", f"foot_{side}"):
                if b in T:
                    T[b] = R @ T[b]
        self.apply(T, drop, shift)
