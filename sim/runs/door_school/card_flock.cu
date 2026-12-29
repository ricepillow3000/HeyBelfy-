typedef unsigned long long u64;
typedef long long i64;

struct Dice { u64 high, low, add_high, add_low, spare; };
struct Now { double x, y, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, on, heard, quiet, close_front, close_left, front, left; };
struct Eye { double strength, offset, gain, light, glare, smudge, edge, jitter; };
struct Body { double thrust, drag, spin_top, spin_up, curve, late, missed, fold; Eye eye; };
struct Heard { double metres, wobble; };
struct Draft { double speed, start, period, period2, phase, phase2, turn; };
struct Wind { double x, y; };
struct Home { double wide, deep; const double *boxes, *rects, *doors; const float* rough; const i64 *rect_room, *first; const unsigned short* way; int n_boxes, n_walls, n_rooms, nx, ny; };

#define TOWN const double *size, const double *boxes, const float *rough, const i64 *n_boxes, const i64 *n_walls, const double *rects, const i64 *rect_room, const double *doors, const i64 *n_rooms, const i64 *grid, const unsigned short *way, const i64 *first
#define HOME(h) Home{size[2 * (h)], size[2 * (h) + 1], boxes + 4 * N_BOXES * (h), rects + 4 * N_RECTS * (h), doors + 4 * N_DOORS * (h), rough + 4 * N_BOXES * (h), rect_room + N_RECTS * (h), first + N_ROOMS * (h), way, (int)n_boxes[h], (int)n_walls[h], (int)n_rooms[h], (int)grid[2 * (h)], (int)grid[2 * (h) + 1]}

__device__ Wind air(const Draft& draft, double clock, double x, double y) {
    return {0.0, 0.0};
}

__device__ u64 roll(Dice& d) {
    u64 low = d.low * DICE_LOW, high = __umul64hi(d.low, DICE_LOW) + d.high * DICE_LOW + d.low * DICE_HIGH;
    d.low = low + d.add_low;
    d.high = high + d.add_high + (d.low < low);
    u64 mix = d.high ^ d.low;
    int turn = d.high >> 58;
    return mix >> turn | mix << (64 - turn & 63);
}

__device__ double share(Dice& d) { return (roll(d) >> 11) * (1.0 / 9007199254740992.0); }

__device__ double between(Dice& d, double low, double high) { return low + (high - low) * share(d); }

__device__ bool coin(Dice& d) {
    u64 half = d.spare;
    if (half >> 32) {
        d.spare = 0;
    } else {
        half = roll(d);
        d.spare = half >> 32 | 1ULL << 32;
    }
    return half >> 31 & 1;
}

__device__ double normal(Dice& d) {
    while (true) {
        u64 r = roll(d);
        int at = r & 0xff;
        u64 size = r >> 9 & 0x000fffffffffffffULL;
        double x = size * ZIG_W[at] * (r >> 8 & 1 ? -1 : 1);
        if (size < ZIG_K[at]) return x;
        if (at == 0) {
            while (true) {
                double far = -ZIG_INV * log1p(-share(d)), tall = -log1p(-share(d));
                if (tall + tall > far * far) return size >> 8 & 1 ? -(ZIG_R + far) : ZIG_R + far;
            }
        }
        if ((ZIG_F[at - 1] - ZIG_F[at]) * share(d) + ZIG_F[at] < exp(-0.5 * x * x)) return x;
    }
}

__device__ double clamp(double x, double low, double high) { return fmin(fmax(x, low), high); }

__device__ double cube(double x) { return x * x * x; }

__device__ double nudge(double x) { return fabs(x) < 1e-12 ? 1e-12 : x; }

__device__ double gap(double x, double y, const double* b) {
    return hypot(fmax(fmax(b[0] - x, x - b[2]), 0.0), fmax(fmax(b[1] - y, y - b[3]), 0.0));
}

__device__ bool inside(double x, double y, const double* b) { return b[0] <= x && x <= b[2] && b[1] <= y && y <= b[3]; }

__device__ int next_near(const Home& h, int k, float x, float y, float far) {
    far += SPARE;
    for (; k < h.n_boxes; k++) {
        const float* b = h.rough + 4 * k;
        float dx = fmaxf(fabsf(x - b[0]) - b[2], 0.0f), dy = fmaxf(fabsf(y - b[1]) - b[3], 0.0f);
        if (dx * dx + dy * dy < far * far) break;
    }
    return k;
}

__device__ int next_hit(const Home& h, int k, float x, float y, float dx, float dy, float far) {
    for (; k < h.n_boxes; k++) {
        const float* b = h.rough + 4 * k;
        float to_x = b[0] - x, to_y = b[1] - y, along = to_x * dx + to_y * dy, deep = b[2] * fabsf(dx) + b[3] * fabsf(dy) + SPARE;
        if (fabsf(to_x * dy - to_y * dx) < b[2] * fabsf(dy) + b[3] * fabsf(dx) + SPARE && along > -deep && along < far + deep) break;
    }
    return k;
}

__device__ bool fits(double x, double y, const Home& h, double r) {
    if (fmin(x, y) < r || x > h.wide - r || y > h.deep - r) return false;
    float fx = x, fy = y, far = r;
    for (int k = next_near(h, 0, fx, fy, far); k < h.n_boxes; k = next_near(h, k + 1, fx, fy, far))
        if (gap(x, y, h.boxes + 4 * k) < r) return false;
    return true;
}

__device__ double ray(double x, double y, double angle, const Home& h, double reach) {
    double dx, dy;
    sincos(angle, &dy, &dx);
    dx = nudge(dx);
    dy = nudge(dy);
    double best = fmin(fmax(-x / dx, (h.wide - x) / dx), fmax(-y / dy, (h.deep - y) / dy));
    float fx = x, fy = y, fdx = dx, fdy = dy, far_now = best;
    for (int k = next_hit(h, 0, fx, fy, fdx, fdy, far_now); k < h.n_boxes; k = next_hit(h, k + 1, fx, fy, fdx, fdy, far_now)) {
        const double* b = h.boxes + 4 * k;
        double p = (b[0] - x) / dx, q = (b[2] - x) / dx, u = (b[1] - y) / dy, v = (b[3] - y) / dy;
        double near = fmax(fmin(p, q), fmin(u, v)), far = fmin(fmax(p, q), fmax(u, v));
        if (near <= far && near >= 0 && near < best) far_now = best = near;
    }
    return fmin(best, reach);
}

__device__ Heard nose(double x, double y, double way, const Home& h, const double* shine, const Eye& eye) {
    double c, s, view = 0.0, signal = 0.0, pull = 0.0, glow = 0.0;
    sincos(way, &s, &c);
    x += (BODY_R - 0.001) * c;
    y += (BODY_R - 0.001) * s;
    float fx = x, fy = y, rx = cos(way + RAY_TURN[0]), ry = sin(way + RAY_TURN[0]), lx = cos(way + RAY_TURN[RAYS - 1]), ly = sin(way + RAY_TURN[RAYS - 1]);
    int ahead[N_BOXES], n = 0;
    for (int k = 0; k < h.n_boxes; k++) {
        const float* b = h.rough + 4 * k;
        float to_x = b[0] - fx, to_y = b[1] - fy;
        if (rx * to_y - ry * to_x + b[3] * fabsf(rx) + b[2] * fabsf(ry) > -SPARE && lx * to_y - ly * to_x - b[3] * fabsf(lx) - b[2] * fabsf(ly) < SPARE) ahead[n++] = k;
    }
    for (int i = 0; i < RAYS; i++) {
        double dx, dy;
        sincos(way + RAY_TURN[i], &dy, &dx);
        dx = nudge(dx);
        dy = nudge(dy);
        double across = fmax(-x / dx, (h.wide - x) / dx), along = fmax(-y / dy, (h.deep - y) / dy), far = fmin(across, along), square = across < along ? fabs(dx) : fabs(dy);
        int seen = across < along ? dx > 0 : 2 + (dy > 0);
        for (int j = 0; j < n; j++) {
            const double* b = h.boxes + 4 * ahead[j];
            double p = (b[0] - x) / dx, q = (b[2] - x) / dx, u = (b[1] - y) / dy, v = (b[3] - y) / dy;
            double in_x = fmin(p, q), in_y = fmin(u, v), near = fmax(in_x, in_y);
            if (near <= fmin(fmax(p, q), fmax(u, v)) && near >= 0 && near < far) {
                far = near;
                square = in_x > in_y ? fabs(dx) : fabs(dy);
                seen = 4 + ahead[j];
            }
        }
        double share = RAY_TALL[i] * (1 - eye.edge * RAY_RIM[i]), close = fmax(far, NEAR_M), back = PHOTONS * eye.strength * shine[seen] * square * share / (close * close);
        view += share;
        signal += back;
        pull += back * far;
        glow += shine[seen] * share;
    }
    pull /= view;
    signal = signal / view + eye.smudge;
    double sun = eye.light * glow / view / WHITE;
    if (signal * fmin(SPADS, TARGET / (signal + FLOOR + sun)) < LEAST || signal < LEAST / SPADS + eye.glare * sun || pull / signal > GATE_M) return {FAR_M, 0.0};
    double metres = pull / signal * (1 + eye.gain) + eye.offset;
    if (!(metres > 0)) return {0.0, 0.0};
    return {metres, eye.jitter * sqrt(STILL_MM * STILL_MM + SHOT * (signal + STRAY * (FLOOR + sun)) / (signal * signal)) / 1000};
}

__device__ double row(double still, double wind, double fold) {
    double push = 0.0;
    for (int back = 0; back < 2; back++) {
        double part = back ? -0.65 : 0.35, tip = copysign(sqrt(fabs(still)), still) * FLAP_SWING / part;
        push += fabs(part) * (tip < wind ? fold : 1.0) * (fabs(tip) > 1e-6 ? (cube(fabs(tip - wind)) - cube(fabs(wind))) / (3 * tip) : -wind * fabs(wind));
    }
    return push * 3 / (FLAP_SWING * FLAP_SWING) / (1 / 0.35 - 1 / 0.65);
}

__device__ double heard(double m) { return m > SENSOR_MAX_M ? MAX_M : clamp(m, 0.0, MAX_M); }

__device__ int look(Dice& d, int move, Now& s, const Home& h, const Body& b, double power, const Draft& draft, const double* shine, float* looks) {
    double was_front = s.front, was_left = s.left, wind = b.spin_top / b.spin_up, wait = fmod(b.late, DT);
    int hard = 0, go = move;
    bool lands = share(d) >= b.missed;
    for (int k = 0; k < SUBSTEPS; k++) {
        if (s.quiet * DT > QUIET_S) s.on = go = IDLE;
        int was = lands && k * DT >= b.late - 1e-9 ? go : s.heard + k * DT < QUIET_S ? (int)s.on : IDLE;
        int then = lands && k * DT + wait >= b.late - 1e-9 ? go : s.heard + k * DT + wait < QUIET_S ? (int)s.on : IDLE;
        if ((then != IDLE || (wait != 0 && was != IDLE)) && fmin(s.close_front, s.close_left) < STOP_M && s.escape <= 0) {
            s.escape = ESCAPE_STEPS;
            s.side = s.close_left < s.close_front || coin(d) ? 1.0 : -1.0;
        }
        for (int half = 0; half < 2; half++) {
            int held = half ? then : was;
            double spell = half ? DT - wait : wait, want_left = 0.0, want_right = 0.0;
            if (held != IDLE) {
                double fwd = power * ((held == FORWARD) - (held == BACK)), turn = power * ((held == RIGHT) - (held == LEFT));
                if (s.escape > 0) {
                    fwd = -ESCAPE_POWER;
                    turn = ESCAPE_TURN * s.side;
                } else if (fwd > 0 && fmin(s.front, s.left) < SLOW_M) {
                    fwd *= SLOW_SHARE;
                    turn += SLOW_TURN;
                }
                turn = clamp(turn, -1.0, 1.0);
                want_left = clamp(fwd + turn, -1.0, 1.0);
                want_right = clamp(fwd - turn, -1.0, 1.0);
            }
            s.left_flap += clamp(want_left - s.left_flap, -RAMP * spell, RAMP * spell);
            s.right_flap += clamp(want_right - s.right_flap, -RAMP * spell, RAMP * spell);
        }
        s.escape -= 1;
        Wind blows = air(draft, s.clock, s.x, s.y);
        double ax = s.vx - blows.x, ay = s.vy - blows.y, c, n;
        sincos(s.heading, &n, &c);
        double ahead = ax * c + ay * n, swing = s.spin * FLAP_ARM;
        double pull = row(copysign(pow(fabs(s.left_flap), b.curve), s.left_flap), ahead + swing, b.fold);
        double shove = row(copysign(pow(fabs(s.right_flap), b.curve), s.right_flap), ahead - swing, b.fold);
        double push = (pull + shove) / 2, turn = (pull - shove) / 2, old_x = s.x, old_y = s.y, speed = sqrt(ax * ax + ay * ay);
        s.spin += (wind * turn - wind / (b.spin_top * b.spin_top) * s.spin * fabs(s.spin)) * DT;
        s.heading -= s.spin * DT;
        sincos(s.heading, &n, &c);
        s.vx += (b.thrust * push * c - b.drag * speed * ax) * DT;
        s.vy += (b.thrust * push * n - b.drag * speed * ay) * DT;
        s.clock += DT;
        s.x += s.vx * DT;
        s.y += s.vy * DT;
        double hit = 0.0;
        if (s.x < BODY_R) { hit = fmax(hit, -s.vx); s.x = BODY_R; s.vx = fmax(s.vx, 0.0); }
        if (s.x > h.wide - BODY_R) { hit = fmax(hit, s.vx); s.x = h.wide - BODY_R; s.vx = fmin(s.vx, 0.0); }
        if (s.y < BODY_R) { hit = fmax(hit, -s.vy); s.y = BODY_R; s.vy = fmax(s.vy, 0.0); }
        if (s.y > h.deep - BODY_R) { hit = fmax(hit, s.vy); s.y = h.deep - BODY_R; s.vy = fmin(s.vy, 0.0); }
        double from_x = s.x, from_y = s.y, done = -1.0;
        for (int last = -1;;) {
            int at = -1;
            double near = BODY_R;
            for (int k = next_near(h, 0, from_x, from_y, near); k < h.n_boxes; k = next_near(h, k + 1, from_x, from_y, near)) {
                double far = gap(from_x, from_y, h.boxes + 4 * k);
                if (far < near && (far > done || (far == done && k > last))) { near = far; at = k; }
            }
            if (at < 0) break;
            done = near;
            last = at;
            const double* box = h.boxes + 4 * at;
            double gx = s.x - clamp(s.x, box[0], box[2]), gy = s.y - clamp(s.y, box[1], box[3]), away = sqrt(gx * gx + gy * gy);
            if (away == 0 || away >= BODY_R) continue;
            double nx = gx / away, ny = gy / away, into = -(s.vx * nx + s.vy * ny);
            s.x += nx * (BODY_R - away);
            s.y += ny * (BODY_R - away);
            hit = fmax(hit, into);
            if (into > 0) { s.vx += into * nx; s.vy += into * ny; }
        }
        if (!fits(s.x, s.y, h, BODY_R - 1e-9)) {
            s.x = old_x;
            s.y = old_y;
            s.vx = s.vy = 0.0;
        }
        hard += hit > GENTLE;
        Heard ahead_of = nose(s.x, s.y, s.heading, h, shine, b.eye), beside = LEFT_PRESENT ? nose(s.x, s.y, s.heading + LEFT_AIM, h, shine, b.eye) : Heard{0.0, 0.0};
        bool answered = false;
        s.close_front = s.close_left = 1e300;
        for (int asks = 3 - ((i64)rint(s.clock / DT) & 1); asks > 0; asks--) {
            s.front = fmax(ahead_of.metres + ahead_of.wobble * normal(d), 0.0);
            s.left = fmax(beside.metres + beside.wobble * normal(d), 0.0);
            if (!LEFT_PRESENT) s.left = NOTHING_M;
            s.close_front = fmin(s.close_front, s.front);
            s.close_left = fmin(s.close_left, s.left);
            answered |= s.front != 0;
        }
        s.quiet = answered ? 0.0 : s.quiet + 1;
    }
    s.on = lands ? go : s.on;
    s.heard = lands ? TICK - b.late : s.heard + TICK;
    for (int k = 0; k < LOOKS - SLOTS; k++) looks[k] = looks[k + SLOTS];
    double f = heard(s.front), was_f = heard(was_front), l = LEFT_PRESENT ? heard(s.left) : MAX_M, was_l = LEFT_PRESENT ? heard(was_left) : MAX_M;
    float* seen = looks + LOOKS - SLOTS;
    for (int k = 0; k < SLOTS; k++) seen[k] = 0;
    seen[0] = f / MAX_M;
    seen[1] = l / MAX_M;
    seen[2] = clamp((f - was_f) / CHANGE_M, -1.0, 1.0);
    seen[3] = clamp((l - was_l) / CHANGE_M, -1.0, 1.0);
    seen[4 + move] = 1;
    seen[9] = fmin(f, l) < BUMP_M;
    return hard;
}

__device__ int whole_in(double x, double y, const Home& h) {
    for (int k = 0; k < N_DOORS; k++)
        if (h.doors[4 * k + 2] > 0 && gap(x, y, h.doors + 4 * k) < BODY_R - 0.001) return -1;
    for (int k = 0; k < N_RECTS; k++)
        if (h.rect_room[k] >= 0 && inside(x, y, h.rects + 4 * k)) return h.rect_room[k];
    return -1;
}

__device__ int spot(double x, int n) { return min(max((int)(x / CELL), 0), n - 1); }

__device__ double togo(const Home& h, int room, double x, double y) {
    return h.way[h.first[room] + spot(x, h.nx) * h.ny + spot(y, h.ny)] / 1000.0;
}

__device__ int nearest(const Home& h, i64 been, double x, double y, double& best) {
    int pick = -1;
    best = 1e300;
    for (int room = 0; room < h.n_rooms; room++) {
        double far = been >> room & 1 ? 1e300 : togo(h, room, x, y);
        if (far < best) { best = far; pick = room; }
    }
    return pick;
}

__device__ int path(const Home& h, int room, double x, double y, double* spots) {
    const unsigned short* way = h.way + h.first[room];
    int i = spot(x, h.nx), j = spot(y, h.ny), next = 0, gate = -1;
    for (int k = 0; k < 6; k++) spots[k] = 0;
    for (int step = 0; step < 600; step++) {
        for (int k = 0; k < N_DOORS; k++)
            if (gate < 0 && h.doors[4 * k + 2] > 0 && inside((i + 0.5) * CELL, (j + 0.5) * CELL, h.doors + 4 * k)) gate = k;
        if (gate >= 0 && next == 3) break;
        int to_i = i, to_j = j;
        double here = way[i * h.ny + j], fall = 0.0;
        for (int di = -1; di < 2; di++)
            for (int dj = -1; dj < 2; dj++) {
                int a = i + di, b = j + dj;
                if ((di || dj) && a >= 0 && a < h.nx && b >= 0 && b < h.ny) {
                    double drop = (here - way[a * h.ny + b]) / sqrt((double)(di * di + dj * dj));
                    if (drop > fall) { fall = drop; to_i = a; to_j = b; }
                }
            }
        bool there = to_i == i && to_j == j;
        i = to_i;
        j = to_j;
        while (next < 3 && (there || step + 1 == SPOTS[next])) {
            spots[2 * next] = (i + 0.5) * CELL - x;
            spots[2 * next + 1] = (j + 0.5) * CELL - y;
            next++;
        }
        if (there) break;
    }
    return gate;
}

extern "C" __global__ void fly(TOWN, int n, Dice* dice, const i64* home, const i64* moves, const double* power, Now* now, const Body* body, const Draft* draft, const double* shine, float* looks,
                               i64* been, i64* ticks, const i64* whole, double* pay, bool* over, i64* news, i64* hits) {
    int e = blockIdx.x * blockDim.x + threadIdx.x;
    if (e >= n) return;
    Home h = HOME(home[e]);
    Dice d = dice[e];
    Now s = now[e];
    Body b = body[e];
    double before, new_rooms = 0;
    int room = nearest(h, been[e], s.x, s.y, before), hard = 0;
    for (int k = 0; k < HOLD; k++) {
        hard += look(d, moves[HOLD * e + k], s, h, b, power[e], draft[e], shine + (4 + N_BOXES) * e, looks + LOOKS * e);
        int here = whole_in(s.x, s.y, h);
        if (here >= 0 && !(been[e] >> here & 1)) {
            been[e] |= 1LL << here;
            new_rooms++;
        }
    }
    ticks[e] += HOLD;
    news[e] = new_rooms;
    hits[e] = hard;
    pay[e] = new_rooms + 0.2 * (room >= 0 ? before - togo(h, room, s.x, s.y) : 0.0) - HIT * hard;
    over[e] = ticks[e] >= whole[e] || been[e] == (1LL << h.n_rooms) - 1;
    now[e] = s;
    dice[e] = d;
}

extern "C" __global__ void begin(TOWN, int n, Dice* dice, Dice* light, i64* home, double* power, Now* now, Body* body, Draft* draft, double* shine, float* looks, i64* been, i64* ticks, i64* whole,
                                 const bool* who, const i64* next, const double* near, const double* facing, const double* seconds, double set_power, int middle, bool* stuck) {
    int e = blockIdx.x * blockDim.x + threadIdx.x;
    if (e >= n || !who[e]) return;
    Dice d = dice[e];
    double drawn_power = between(d, DEFAULT_POWER, 1.0);
    bool plain = share(d) < 0.5;
    Body b;
    b.thrust = exp(between(d, LOG_THRUST[0], LOG_THRUST[1]));
    b.drag = between(d, DRAG[0], DRAG[1]);
    b.spin_top = exp(between(d, LOG_SPIN_TOP[0], LOG_SPIN_TOP[1]));
    b.spin_up = between(d, SPIN_UP[0], SPIN_UP[1]);
    b.curve = between(d, 1.0, 2.0);
    b.late = 0.022 + between(d, 0.0, 2 * WIFI_S);
    roll(d);
    roll(d);
    b.missed = MISSED;
    b.fold = between(d, fmax(0.0, 0.65 * (1 / 0.35 - (1 / 0.35 - 1 / 0.65) * TOP_THRUST / b.thrust)), 1.0);
    if (middle < 0 ? plain : middle) b = Body{MIDDLE};
    power[e] = set_power > 0 ? set_power : drawn_power;
    Draft blows;
    blows.speed = 0.0;
    blows.start = between(d, -PI, PI);
    blows.period = between(d, 30.0, 120.0);
    blows.period2 = between(d, 30.0, 120.0);
    blows.phase = between(d, -PI, PI);
    blows.phase2 = between(d, -PI, PI);
    double side = coin(d) ? 1.0 : -1.0;
    blows.turn = side * 2 * PI / exp(between(d, LOG_AROUND[0], LOG_AROUND[1]));
    home[e] = next[e];
    ticks[e] = 0;
    whole[e] = (i64)rint(seconds[e] / TICK);
    Home h = HOME(home[e]);
    Dice l = light[e];
    double *eye = &b.eye.strength, *shines = shine + (4 + N_BOXES) * e;
    for (int k = 0; k < 8; k++) eye[k] = between(l, EYE[2 * k], EYE[2 * k + 1]);
    b.eye.light = exp(between(l, LOG_LIGHT[0], LOG_LIGHT[1]));
    double paint = between(l, PAINT[0], PAINT[1]);
    for (int k = 0; k < 4 + N_BOXES; k++) shines[k] = k < 4 + h.n_walls ? paint : k < 4 + h.n_boxes ? between(l, THINGS[0], THINGS[1]) : 0.0;
    light[e] = l;
    double x, y, far, spots[6];
    int here = -1, room = -1;
    bool found = false;
    for (int tries = 0; tries < 4000 && !found; tries++) {
        x = between(d, BODY_R, h.wide - BODY_R);
        y = between(d, BODY_R, h.deep - BODY_R);
        here = whole_in(x, y, h);
        if (here < 0 || !fits(x, y, h, BODY_R + 0.02)) continue;
        room = nearest(h, 1LL << here, x, y, far);
        found = far < 60 && (far <= near[e] || tries >= 3000);
    }
    if (!found) {
        stuck[e] = true;
        return;
    }
    path(h, room, x, y, spots);
    Now s = {};
    s.x = x;
    s.y = y;
    s.heading = atan2(spots[3], spots[2]) + between(d, -facing[e], facing[e]);
    float* seen = looks + LOOKS * e;
    for (int k = 0; k < LOOKS; k++) seen[k] = 0;
    Now met = s;
    look(d, IDLE, met, h, b, power[e], blows, shines, seen);
    for (int k = LOOKS - SLOTS + 2; k < LOOKS - 1; k++) seen[k] = 0;
    s.quiet = met.quiet > 0;
    s.close_front = met.close_front;
    s.close_left = met.close_left;
    s.front = met.front;
    s.left = met.left;
    been[e] = 1LL << here;
    now[e] = s;
    body[e] = b;
    draft[e] = blows;
    dice[e] = d;
}

extern "C" __global__ void tell(TOWN, int n, const i64* home, const double* power, const Now* now, const Body* body, const Draft* draft, const float* looks, const i64* been, const i64* ticks, const i64* whole, float* told) {
    int e = blockIdx.x * blockDim.x + threadIdx.x;
    if (e >= n) return;
    Home h = HOME(home[e]);
    Now s = now[e];
    Body b = body[e];
    float* out = told + TOLD * e;
    double c = cos(s.heading), m = sin(s.heading), far, spots[6];
    Wind blows = air(draft[e], s.clock, s.x, s.y);
    for (int k = 0; k < TOLD; k++) out[k] = 0;
    out[0] = (s.vx * c + s.vy * m) / 0.1;
    out[1] = (s.vy * c - s.vx * m) / 0.1;
    out[2] = s.spin / 0.3;
    out[3] = s.left_flap;
    out[4] = s.right_flap;
    out[5] = fmax(s.escape, 0.0) / 12 * s.side;
    out[6] = (blows.x * c + blows.y * m) / 0.05;
    out[7] = (blows.y * c - blows.x * m) / 0.05;
    out[8] = log(b.thrust / AS_BUILT);
    out[9] = (b.drag - 0.29) * 10;
    out[10] = log(b.spin_top / 0.48);
    out[11] = b.spin_up / 20;
    out[12] = b.curve - 1.5;
    out[13] = b.late * 5;
    int room = nearest(h, been[e], s.x, s.y, far);
    if (room >= 0) {
        out[14] = fmin(togo(h, room, s.x, s.y), 8.0) / 4;
        int gate = path(h, room, s.x, s.y, spots);
        for (int k = 0; k < 3; k++) {
            out[15 + 2 * k] = spots[2 * k] * c + spots[2 * k + 1] * m;
            out[16 + 2 * k] = spots[2 * k + 1] * c - spots[2 * k] * m;
        }
        if (gate >= 0) {
            const double* door = h.doors + 4 * gate;
            double dx = (door[0] + door[2]) / 2 - s.x, dy = (door[1] + door[3]) / 2 - s.y, wide = door[2] - door[0], deep = door[3] - door[1];
            double ahead = wide > deep ? m : c, aside = wide > deep ? c : -m;
            double sign = ahead * (spots[4] * c + spots[5] * m) + aside * (spots[5] * c - spots[4] * m) >= 0 ? 1.0 : -1.0;
            out[41] = clamp(dx * c + dy * m, -3.0, 3.0);
            out[42] = clamp(dy * c - dx * m, -3.0, 3.0);
            out[43] = sign * ahead;
            out[44] = sign * aside;
            out[45] = (fmax(wide, deep) - 2 * BODY_R) * 5;
        }
    }
    for (int k = 0; k < 8; k++) out[21 + k] = (ray(s.x, s.y, s.heading + k * PI / 4, h, 2.0 + BODY_R) - BODY_R) / 2;
    for (int k = 0; k < SLOTS; k++) out[29 + k] = looks[LOOKS * e + LOOKS - SLOTS + k];
    out[39] = 1 - (double)ticks[e] / whole[e];
    out[40] = room >= 0;
    out[46] = (power[e] - 0.8) * 5;
    out[47] = b.fold;
}
