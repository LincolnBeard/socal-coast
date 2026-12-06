"""Module 1.3: 10 m MOP partition -> breaking height -> face height (ft).

Per partition:
 1. Linear dispersion  w^2 = g k tanh(k h);  cg = (w/k)/2 (1 + 2kh/sinh 2kh).
 2. Equivalent deep water: K_s = sqrt(cg0 / cg(h10)), Snell from the
    10 m point to deep water, K_r10 = sqrt(cos th0 / cos th10),
    H0 = Hs_p / (K_s K_r10)  (unrefracted deep-water equivalent).
 3. Breaker height, Komar & Gaughan, as given in the Coastal Engineering
    Manual EM 1110-2-1100 Part II-4, eq. II-4-8 (cited there as Komar and
    Gaughan 1973; the paper was given at ICCE 13 in 1972 and printed in
    the 1973 proceedings):
        Hb / H0' = 0.56 (H0' / L0)^(-1/5),   L0 = g T^2 / 2 pi
    which is algebraically Hb = 0.39 g^(1/5) (T H0'^2)^(2/5)
    (0.56 / (2 pi)^(1/5) = 0.388). H0' is the "equivalent unrefracted
    deepwater wave height" (CEM II-4), so refraction from deep water to
    the break is applied to H0 before the formula: H0' = H0 K_rb with
    th_b from Snell at the shallow-water celerity sqrt(g h_b), iterated.
    (The architecture draft's step list omitted this; without it an
    oblique swell breaks as if it arrived square on.)
 4. Depth cap, Battjes (1974) breaker index as given on the Coastal Wiki
    "Breaker index" page: gamma_b = 1.06 + 0.14 ln(xi_b),
    xi_b = m / sqrt(H0/L0), clamped here to [0.6, 1.2] (the formula is an
    empirical fit valid over a restricted range of xi; clamp is ours).
    If the tide-adjusted controlling depth h_profile + eta is shallower
    than Hb / gamma_b, Hb = gamma_b (h_profile + eta).
 5. Combine: Hb_tot = sqrt(sum Hb_p^2); the dominant partition's Tp/Dp.
 6. Face (ft): face_min = 3.281 C Hb_tot, face_max = x1.27 (H1/10),
    face_set = x1.67 (H1/100), C = C_spot (default 1.2, NOT fitted).
 7. R_spot(eta) tide response: default 1.0 (no fitted curve exists).

Every constant marked PRIOR is a published prior or a design default,
never a fitted parameter. Fitted values (C_spot, R_spot) would be
private and live in ~/socal-coast-private-staging/, not here.
"""
import math

G = 9.80665
M_TO_FT = 3.28084
C_SPOT_DEFAULT = 1.2           # PRIOR (architecture doc), not fitted
H110_OVER_HS = 1.27            # Rayleigh H1/10 / H1/3
H1100_OVER_HS = 1.67           # Rayleigh H1/100 / H1/3
GAMMA_CLAMP = (0.6, 1.2)

# Per-spot profile priors. PRIOR, uncalibrated, public (no fitted
# values). slope: representative surf-zone bed slope; control_depth_m:
# depth below MLLW of the feature that controls breaking (bar crest or
# outer bar) for the depth cap. Both are order-of-magnitude priors for
# OC beach breaks; the cap only binds for big surf at low tide.
SPOT_PROFILES = {
    "default": {"slope": 0.02, "control_depth_m": 2.0, "c_spot": C_SPOT_DEFAULT},
}


def wavenumber(T, h):
    """Solve w^2 = g k tanh(k h) by Newton from the Eckart guess."""
    w = 2.0 * math.pi / T
    k0 = w * w / G
    k = k0 / math.sqrt(math.tanh(k0 * h)) if h > 0 else k0
    for _ in range(50):
        th = math.tanh(k * h)
        f = G * k * th - w * w
        df = G * th + G * k * h * (1.0 - th * th)
        dk = f / df
        k -= dk
        if abs(dk) < 1e-12 * k:
            break
    return k


def celerity(T, h):
    k = wavenumber(T, h)
    return (2.0 * math.pi / T) / k


def group_velocity(T, h):
    k = wavenumber(T, h)
    c = (2.0 * math.pi / T) / k
    kh = k * h
    n = 0.5 * (1.0 + (2.0 * kh / math.sinh(2.0 * kh) if kh < 350 else 0.0))
    return n * c


def deep_c(T):
    return G * T / (2.0 * math.pi)


def deep_L(T):
    return G * T * T / (2.0 * math.pi)


def shoaling_coeff(T, h):
    return math.sqrt((0.5 * deep_c(T)) / group_velocity(T, h))


def snell(theta_deg, c_from, c_to):
    """Angle (deg, relative to shore normal) after moving from celerity
    c_from to c_to. Returns None past the critical angle."""
    s = math.sin(math.radians(theta_deg)) * c_to / c_from
    if abs(s) >= 1.0:
        return None
    return math.degrees(math.asin(s))


def refraction_coeff(theta_a, theta_b):
    return math.sqrt(math.cos(math.radians(theta_a)) / math.cos(math.radians(theta_b)))


def deepwater_equivalent(hs, T, h10, rel_deg):
    """H0 (unrefracted deep water) and th0 from Hs at depth h10."""
    rel = max(-89.0, min(89.0, rel_deg or 0.0))
    c10 = celerity(T, h10)
    th0 = snell(rel, c10, deep_c(T))
    if th0 is None:  # cannot exist in deep water at this angle: treat as 89
        th0 = math.copysign(89.0, rel)
    ks = shoaling_coeff(T, h10)
    kr = refraction_coeff(th0, rel)
    return hs / (ks * kr), th0


def komar_gaughan(H0p, T):
    """CEM II-4-8: Hb = 0.56 H0' (H0'/L0)^(-1/5)."""
    if H0p <= 0:
        return 0.0
    return 0.56 * H0p * (H0p / deep_L(T)) ** (-0.2)


def battjes_gamma(slope, H0, T):
    if H0 <= 0:
        return GAMMA_CLAMP[1]
    xi = slope / math.sqrt(H0 / deep_L(T))
    g = 1.06 + 0.14 * math.log(xi)
    return max(GAMMA_CLAMP[0], min(GAMMA_CLAMP[1], g))


def breaking(hs, T, h10, rel_deg, eta_m, profile):
    """One partition at 10 m -> breaking. Returns a dict of the steps."""
    H0, th0 = deepwater_equivalent(hs, T, h10, rel_deg)
    gamma = battjes_gamma(profile["slope"], H0, T)
    # Refract deep -> break; iterate because h_b depends on Hb.
    hb_ = komar_gaughan(H0, T)
    kr_b = 1.0
    for _ in range(20):
        hdepth = max(hb_ / gamma, 0.05)
        thb = snell(th0, deep_c(T), math.sqrt(G * hdepth))
        kr_b = refraction_coeff(th0, thb if thb is not None else 0.0)
        new = komar_gaughan(H0 * kr_b, T)
        if abs(new - hb_) < 1e-6:
            hb_ = new
            break
        hb_ = new
    hb_uncapped = hb_
    depth_avail = profile["control_depth_m"] + (eta_m or 0.0)
    capped = False
    if depth_avail > 0 and hb_ / gamma > depth_avail:
        hb_ = gamma * depth_avail
        capped = True
    return {"H0_m": H0, "theta0_deg": th0, "kr_b": kr_b, "gamma_b": gamma,
            "hb_uncapped_m": hb_uncapped, "hb_m": hb_, "depth_capped": capped,
            "h_break_m": hb_uncapped / gamma}


def face_from_partitions(parts, h10, eta_m, profile=None, r_spot=1.0):
    """Combine partitions (each with hs_m, tp_s, rel_deg) into face
    heights in feet. Partitions with no direction break as shore-normal."""
    profile = profile or SPOT_PROFILES["default"]
    c = profile.get("c_spot", C_SPOT_DEFAULT)
    per = []
    for p in parts:
        b = breaking(p["hs_m"], p["tp_s"], h10, p.get("rel_deg"), eta_m, profile)
        per.append({**p, **b})
    hb_tot = math.sqrt(sum(x["hb_m"] ** 2 for x in per)) if per else 0.0
    dom = max(per, key=lambda x: x["hb_m"]) if per else None
    base = M_TO_FT * c * hb_tot * r_spot
    return {"hb_tot_m": hb_tot,
            "face_min_ft": base,
            "face_max_ft": base * H110_OVER_HS,
            "face_set_ft": base * H1100_OVER_HS,
            "c_spot": c, "r_spot": r_spot,
            "dominant": {"tp_s": dom["tp_s"], "dp_deg": dom.get("dp_deg"),
                         "role": dom.get("role")} if dom else None,
            "any_depth_capped": any(x["depth_capped"] for x in per),
            "partitions": per}
