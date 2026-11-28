"""Generate the app icon (icon.png 1024x1024 + Controller Mapper.icns)."""
import os
import subprocess
import pygame

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
S = 4                    # supersampling factor
N = 1024 * S


def sc(v):
    return int(v * S)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rrect(surf, color, rect, radius):
    pygame.draw.rect(surf, color, [sc(v) for v in rect], border_radius=sc(radius))


def main():
    pygame.init()
    canvas = pygame.Surface((N, N), pygame.SRCALPHA)

    # --- macOS-style tile: 824x824 at (100,100), radius ~185, with soft shadow
    tile_rect = (100, 100, 824, 824)
    shadow = pygame.Surface((N, N), pygame.SRCALPHA)
    for i in range(24, 0, -1):
        a = int(5 * (24 - i) / 24) + 1
        rrect(shadow, (0, 0, 0, a), (100 - i / 2, 112 - i / 2 + 6, 824 + i, 824 + i), 185 + i / 2)
    canvas.blit(shadow, (0, 0))

    grad = pygame.Surface((N, N), pygame.SRCALPHA)
    top, bottom = (58, 72, 190), (16, 18, 48)
    for y in range(sc(100), sc(924)):
        t = (y - sc(100)) / sc(824)
        pygame.draw.line(grad, lerp(top, bottom, t) + (255,), (0, y), (N, y))
    mask = pygame.Surface((N, N), pygame.SRCALPHA)
    rrect(mask, (255, 255, 255, 255), tile_rect, 185)
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    canvas.blit(grad, (0, 0))

    # subtle top highlight
    hl = pygame.Surface((N, N), pygame.SRCALPHA)
    pygame.draw.ellipse(hl, (255, 255, 255, 22), [sc(v) for v in (40, -260, 944, 640)])
    hl.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    canvas.blit(hl, (0, 0))

    # --- controller silhouette
    white = (245, 247, 255)
    pad = pygame.Surface((N, N), pygame.SRCALPHA)
    rrect(pad, white, (232, 330, 560, 230), 115)
    pygame.draw.ellipse(pad, white, [sc(v) for v in (205, 380, 230, 340)])
    pygame.draw.ellipse(pad, white, [sc(v) for v in (589, 380, 230, 340)])
    # shadow under controller
    sh = pygame.Surface((N, N), pygame.SRCALPHA)
    sh.blit(pad, (0, sc(14)))
    sh.fill((0, 0, 30, 90), special_flags=pygame.BLEND_RGBA_MIN)
    canvas.blit(sh, (0, 0))
    canvas.blit(pad, (0, 0))

    ink = (34, 40, 90)
    # d-pad
    cx, cy = 345, 450
    rrect(canvas, ink, (cx - 22, cy - 62, 44, 124), 10)
    rrect(canvas, ink, (cx - 62, cy - 22, 124, 44), 10)
    # face buttons
    bx, by, d = 680, 450, 48
    syms = {"tri": ((0, -d), (52, 220, 160)), "cir": ((d, 0), (255, 92, 108)),
            "crs": ((0, d), (100, 160, 255)), "sqr": ((-d, 0), (220, 120, 230))}
    for name, ((ox, oy), col) in syms.items():
        x, y = bx + ox, by + oy
        pygame.draw.circle(canvas, ink, (sc(x), sc(y)), sc(27))
        k, w = 12, sc(5)
        if name == "tri":
            pygame.draw.polygon(canvas, col, [(sc(x), sc(y - k - 2)), (sc(x - k - 2), sc(y + k - 2)), (sc(x + k + 2), sc(y + k - 2))], w)
        elif name == "cir":
            pygame.draw.circle(canvas, col, (sc(x), sc(y)), sc(k), w)
        elif name == "crs":
            pygame.draw.line(canvas, col, (sc(x - k), sc(y - k)), (sc(x + k), sc(y + k)), w)
            pygame.draw.line(canvas, col, (sc(x - k), sc(y + k)), (sc(x + k), sc(y - k)), w)
        else:
            rrect(canvas, col, (x - k, y - k, 2 * k, 2 * k), 2)
            rrect(canvas, ink, (x - k + 5, y - k + 5, 2 * k - 10, 2 * k - 10), 1)
    # sticks
    for x in (425, 599):
        pygame.draw.circle(canvas, ink, (sc(x), sc(560)), sc(46))
        pygame.draw.circle(canvas, (70, 80, 150), (sc(x), sc(560)), sc(30))

    # --- keyboard keycap (bottom right) with arrow from controller
    kx, ky, ks = 612, 640, 190
    rrect(canvas, (0, 0, 20, 120), (kx + 6, ky + 16, ks, ks), 40)
    rrect(canvas, (210, 214, 230), (kx, ky, ks, ks), 40)
    rrect(canvas, (255, 255, 255), (kx + 16, ky + 12, ks - 32, ks - 44), 30)
    font = pygame.font.SysFont("Helvetica", sc(120), bold=True)
    t = font.render("A", True, ink)
    canvas.blit(t, t.get_rect(center=(sc(kx + ks / 2), sc(ky + ks / 2 - 12))))
    # orange accent ring = "mapping"
    pygame.draw.circle(canvas, (255, 170, 40), (sc(kx + ks - 10), sc(ky + 10)), sc(34))
    pygame.draw.circle(canvas, (255, 255, 255), (sc(kx + ks - 10), sc(ky + 10)), sc(34), sc(6))
    a = [(kx + ks - 26, ky + 10), (kx + ks + 4, ky + 10)]
    pygame.draw.line(canvas, (255, 255, 255), *[(sc(p[0]), sc(p[1])) for p in a], sc(7))
    pygame.draw.polygon(canvas, (255, 255, 255), [(sc(kx + ks + 10), sc(ky + 10)),
                                                  (sc(kx + ks - 2), sc(ky - 2)),
                                                  (sc(kx + ks - 2), sc(ky + 22))])

    icon = pygame.transform.smoothscale(canvas, (1024, 1024))
    png = os.path.join(HERE, "icon.png")
    pygame.image.save(icon, png)

    # --- build .icns
    iconset = os.path.join(HERE, "icon.iconset")
    os.makedirs(iconset, exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            px = size * scale
            name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
            pygame.image.save(pygame.transform.smoothscale(icon, (px, px)), os.path.join(iconset, name))
    subprocess.run(["iconutil", "-c", "icns", iconset, "-o", os.path.join(HERE, "icon.icns")], check=True)
    print("wrote", png, "and icon.icns")


if __name__ == "__main__":
    main()
