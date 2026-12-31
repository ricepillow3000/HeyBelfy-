const float DT = 0.1f, CELL = 0.05f, NOTHING = 9.999f, PI = 3.14159265f;
const int IDLE = 0, FORWARD = 1, BACK = 2, LEFT = 3, RIGHT = 4;
const int STEPS = 3, RAYS = 27, SLOTS = 10, LOOKS = 40;

struct Box { float x0, y0, x1, y1; };

struct Home {
  float wide, deep, rows, columns, boxes, walls, rooms;
  Box box[30], rect[5];
  float room_of[5];
  Box door[3];
};

struct Reading { float metres, wobble; };

struct Dice {
  unsigned state;
  __device__ float uniform() {
    state = state * 747796405u + 2891336453u;
    unsigned word = ((state >> ((state >> 28) + 4)) ^ state) * 277803737u;
    return (((word >> 22) ^ word) >> 8) / 16777216.0f;
  }
  __device__ float normal() {
    float size = sqrtf(-2 * logf(1 - uniform()));
    return size * cosf(2 * PI * uniform());
  }
};

__device__ float clamp(float value, float low, float high) { return fminf(fmaxf(value, low), high); }

__device__ float gap(float x, float y, const Box& box) {
  return hypotf(x - clamp(x, box.x0, box.x1), y - clamp(y, box.y0, box.y1));
}

__device__ float flap_push(float swept, float wind, float fold) {
  if (fabsf(swept) < 1e-4f) return -wind * fabsf(wind) * (wind > 0 ? fold : 1) * LONG;
  float square = swept * swept, push = 0;
  wind *= 1 - square / 6 + square * square * 7 / 360;
  for (float part : {SHARE, SHARE - 1}) {
    float rate = 2 * swept * BEAT / part;
    float tip = rate * (HUB + LONG) - wind, root = rate * HUB - wind;
    float outer = (tip < 0 ? fold : 1) * fabsf(tip * tip * tip);
    float inner = (root < 0 ? fold : 1) * fabsf(root * root * root);
    push += fabsf(part) * (outer - inner) / (3 * rate);
  }
  return push * (1 - square / 6);
}

__device__ void flippers(const Now& now, const Body& body, float ahead, float& push, float& twist) {
  float lost = body.give * (now.left + now.right) / 2;
  push = twist = 0;
  for (float side : {1.0f, -1.0f}) {
    for (float strip : {-WIDE / sqrtf(12.0f), WIDE / sqrtf(12.0f)}) {
      float y = side * (ARM + strip), power = side > 0 ? now.left : now.right;
      float force = 0.3f * body.plate * WIDE * flap_push(SWING * (power - lost), ahead + now.spin * y, body.fold);
      push += force;
      twist += force * y;
    }
  }
}

__device__ float spin_drag(float spin, float yaw) {
  float disc = 2 * 1.3f * 0.6f * 3.87f * sqrtf(1.5e-5f) * RADIUS * RADIUS * RADIUS * RADIUS;
  return yaw * disc * spin * sqrtf(fabsf(spin));
}

__device__ void ramp(Now& now, int move, float seconds) {
  float ahead = POWER * ((move == FORWARD) - (move == BACK)), turn = POWER * ((move == RIGHT) - (move == LEFT));
  if (move != IDLE && now.escape > 0) {
    ahead = -POWER;
    turn = ESCAPE_TURN * now.side;
  } else if (ahead > 0 && now.front < SLOW) {
    ahead *= SLOW_SHARE;
    turn += SLOW_TURN;
  }
  float most = RAMP * seconds;
  now.left += clamp(clamp(ahead + turn, -1, 1) - now.left, -most, most);
  now.right += clamp(clamp(ahead - turn, -1, 1) - now.right, -most, most);
}

__device__ float bump(Now& now, const Body& body, float nx, float ny, float deep) {
  now.x += nx * deep;
  now.y += ny * deep;
  float into = -(now.vx * nx + now.vy * ny);
  if (into <= 0) return 0;
  float along = -now.vx * ny + now.vy * nx + now.spin * RADIUS;
  float grip = RADIUS * body.mass / body.inertia;
  float rubbed = copysignf(fminf(RUB * into, fabsf(along) / (1 + RADIUS * grip)), along);
  now.vx += into * nx + rubbed * ny;
  now.vy += into * ny - rubbed * nx;
  now.spin -= rubbed * grip;
  return into;
}

__device__ bool touch(Now& now, const Body& body, const Home& home, float& hit) {
  bool touched = false;
  float walls[4][3] = {{1, 0, RADIUS - now.x},
                       {-1, 0, now.x + RADIUS - home.wide},
                       {0, 1, RADIUS - now.y},
                       {0, -1, now.y + RADIUS - home.deep}};
  for (auto& wall : walls) {
    if (wall[2] <= 0) continue;
    hit = fmaxf(hit, bump(now, body, wall[0], wall[1], wall[2]));
    touched = true;
  }
  for (int again = 0; again < 4; again++) {
    float near = RADIUS - 1e-6f;
    int pick = -1;
    for (int k = 0; k < home.boxes; k++) {
      float far = gap(now.x, now.y, home.box[k]);
      if (far < near) near = far, pick = k;
    }
    if (pick < 0 || near == 0) break;
    const Box& box = home.box[pick];
    float nx = (now.x - clamp(now.x, box.x0, box.x1)) / near;
    float ny = (now.y - clamp(now.y, box.y0, box.y1)) / near;
    hit = fmaxf(hit, bump(now, body, nx, ny, RADIUS - near));
    touched = true;
  }
  return touched;
}

__device__ bool fits(const Now& now, const Home& home) {
  float room = RADIUS - 1e-5f;
  bool ok = fminf(now.x, now.y) >= room && now.x <= home.wide - room && now.y <= home.deep - room;
  for (int k = 0; k < home.boxes; k++) ok &= gap(now.x, now.y, home.box[k]) >= room;
  return ok;
}

template <int N>
__device__ void cast(float x, float y, float* dx, float* dy, const Home& home, unsigned boxes, float* best, int* seen,
                     float* square) {
  #pragma unroll
  for (int i = 0; i < N; i++) {
    dx[i] = fabsf(dx[i]) < 1e-9f ? 1e-9f : dx[i];
    dy[i] = fabsf(dy[i]) < 1e-9f ? 1e-9f : dy[i];
    float ix = 1 / dx[i], iy = 1 / dy[i];
    float across = fmaxf(-x * ix, (home.wide - x) * ix), along = fmaxf(-y * iy, (home.deep - y) * iy);
    best[i] = fminf(across, along);
    square[i] = across < along ? fabsf(dx[i]) : fabsf(dy[i]);
    seen[i] = across < along ? dx[i] > 0 : 2 + (dy[i] > 0);
  }
  for (; boxes; boxes &= boxes - 1) {
    int k = __ffs(boxes) - 1;
    const Box box = home.box[k];
    #pragma unroll
    for (int i = 0; i < N; i++) {
      float ix = 1 / dx[i], iy = 1 / dy[i];
      float a = (box.x0 - x) * ix, b = (box.x1 - x) * ix, c = (box.y0 - y) * iy, d = (box.y1 - y) * iy;
      float in_x = fminf(a, b), in_y = fminf(c, d), near = fmaxf(in_x, in_y), out = fminf(fmaxf(a, b), fmaxf(c, d));
      if (near <= out && near >= 0 && near < best[i]) {
        best[i] = near;
        square[i] = in_x > in_y ? fabsf(dx[i]) : fabsf(dy[i]);
        seen[i] = 4 + k;
      }
    }
  }
}

__device__ unsigned in_view(float x, float y, float c, float s, float slant, const Home& home) {
  unsigned seen = 0;
  float rx = c + s * slant, ry = s - c * slant, lx = c - s * slant, ly = s + c * slant;
  for (int k = 0; k < home.boxes; k++) {
    float x0 = home.box[k].x0 - x, x1 = home.box[k].x1 - x, y0 = home.box[k].y0 - y, y1 = home.box[k].y1 - y;
    bool left_of_right = fmaxf(rx * y0, rx * y1) - fminf(ry * x0, ry * x1) >= 0;
    bool right_of_left = fminf(lx * y0, lx * y1) - fmaxf(ly * x0, ly * x1) <= 0;
    seen |= (unsigned)(left_of_right && right_of_left) << k;
  }
  return seen;
}

__device__ Reading nose(const Now& now, const Body& body, const Home& home, const float* shine) {
  float c = cosf(now.heading), s = sinf(now.heading);
  float x = now.x + (RADIUS - 0.001f) * c, y = now.y + (RADIUS - 0.001f) * s;
  float view = 0, signal = 0, pull = 0, glow = 0, side = sqrtf(0.5f), slant = tanf(CORNER);
  unsigned boxes = in_view(x, y, c, s, side * slant, home);
  float dx[RAYS], dy[RAYS], far[RAYS], square[RAYS];
  int seen[RAYS];
  #pragma unroll
  for (int i = 0; i < RAYS; i++) {
    float tilt = side * ((2 * i + 1) / (float)RAYS - 1) * slant, straight = 1 / sqrtf(1 + tilt * tilt);
    dx[i] = (c - s * tilt) * straight;
    dy[i] = (s + c * tilt) * straight;
  }
  cast<RAYS>(x, y, dx, dy, home, boxes, far, seen, square);
  #pragma unroll
  for (int i = 0; i < RAYS; i++) {
    float off = side * ((2 * i + 1) / (float)RAYS - 1);
    float share = side * (1 - body.edge * (off * off + side * side / 3)), close = fmaxf(far[i], NEAR_M);
    float back = PHOTONS * body.strength * shine[seen[i]] * square[i] * share / (close * close);
    view += share;
    signal += back;
    pull += back * far[i];
    glow += shine[seen[i]] * share;
  }
  pull /= view;
  signal = signal / view + body.smudge;
  float sun = body.light * glow / view / WHITE;
  bool dim = signal * fminf(SPADS, TARGET / (signal + FLOOR + sun)) < LEAST;
  if (dim || signal < LEAST / SPADS + body.glare * sun || pull / signal > GATE_M) return {NOTHING, 0};
  float metres = pull / signal * (1 + body.gain) + body.offset;
  float wobble = sqrtf(STILL_MM * STILL_MM + SHOT * (signal + STRAY * (FLOOR + sun)) / (signal * signal)) / 1000;
  return metres > 0 ? Reading{metres, body.jitter * wobble} : Reading{0, 0};
}

__device__ void look(Now& now, const Body& body, const Home& home, const float* shine, Dice& dice) {
  Reading saw = nose(now, body, home, shine);
  bool answered = false;
  now.close = NOTHING;
  for (int k = 0; k < 3 - (int)now.steps % 2; k++) {
    now.front = fmaxf(saw.metres + saw.wobble * dice.normal(), 0);
    if (ZEROS > 0 && dice.uniform() < ZEROS) now.front = 0;
    now.close = fminf(now.close, now.front);
    answered |= now.front != 0;
  }
  now.quiet = answered ? 0 : now.quiet + 1;
  if (now.quiet * DT > SILENT - 0.01f) now.front = 0;
}

__device__ float wind_way(const Now& now, const Body& body, float turned_at) {
  float clock = now.steps * DT, turning = copysignf(2 * PI / body.around, body.way_round) * turned_at;
  float sway_a = sinf(2 * PI * clock / body.sway_a + body.phase_a);
  float sway_b = sinf(2 * PI * clock / body.sway_b + body.phase_b);
  return body.wind_from + turning + sway_a + sway_b;
}

__device__ void fly_a_step(Now& now, const Body& body, const Home& home, float turned_at, Out& out) {
  float way = wind_way(now, body, turned_at), push, twist, gust_x = 0, gust_y = 0;
  if (CARRY > 0) {
    Now later = now;
    later.steps += 1;
    way = wind_way(now, body, now.steps * DT);
    float next = wind_way(later, body, later.steps * DT);
    gust_x = CARRY * body.air * (cosf(next) - cosf(way)) / DT;
    gust_y = CARRY * body.air * (sinf(next) - sinf(way)) / DT;
  }
  const int parts = (int)SUB;
  const float step = DT / parts;
  for (int part = 0; part < parts; part++) {
  float hit = 0;
  float ax = now.vx - body.air * cosf(way) - gust_x * part * step;
  float ay = now.vy - body.air * sinf(way) - gust_y * part * step;
  flippers(now, body, ax * cosf(now.heading) + ay * sinf(now.heading), push, twist);
  now.spin += (twist - spin_drag(now.spin, body.yaw)) / body.inertia * step;
  now.heading -= now.spin * step;
  float drag = 0.6f * body.cda * DRAG_AT / (DRAG_AT + body.crawl) * (hypotf(ax, ay) + body.crawl);
  now.vx += ((push * cosf(now.heading) - drag * ax) / body.mass + gust_x) * step;
  now.vy += ((push * sinf(now.heading) - drag * ay) / body.mass + gust_y) * step;
  float x = now.x, y = now.y;
  now.x += now.vx * step;
  now.y += now.vy * step;
  out.touches += touch(now, body, home, hit);
  if (!fits(now, home)) now.x = x, now.y = y, now.vx = now.vy = 0;
  out.hits += hit > GENTLE;
  }
  now.steps += 1;
}

__device__ bool tired(const Now& now) { return REST > 0 && now.flown * DT > TIRED + 0.01f; }

__device__ void one_look(Now& now, const Body& body, const Home& home, const float* shine, int move, Dice& dice,
                         Out& out, float* looks) {
  if (tired(now)) move = IDLE;
  int late = (int)(body.late / DT), go = move;
  float wait = body.late - late * DT, before = now.front, turned_at = now.steps * DT;
  bool lost = dice.uniform() < body.missed;
  for (int k = 0; k < STEPS; k++) {
    if (now.quiet * DT > SILENT - 0.01f || tired(now)) go = now.on = IDLE;
    int was = !lost && k > late ? go : now.heard + k * DT < SILENT ? (int)now.on : IDLE;
    int next = !lost && k >= late ? go : now.heard + k * DT + wait < SILENT ? (int)now.on : IDLE;
    if ((next != IDLE || was != IDLE) && now.close < STOP && now.escape <= 0) {
      now.escape = ESCAPE_STEPS;
      now.side = now.toss;
    }
    ramp(now, was, wait);
    ramp(now, next, DT - wait);
    bool up = was != IDLE || next != IDLE || fmaxf(fabsf(now.left), fabsf(now.right)) >= 0.02f;
    now.rested = up ? 0 : now.rested + 1;
    now.flown = now.rested * DT > REST + 0.01f ? 0 : now.flown + up;
    now.escape -= 1;
    fly_a_step(now, body, home, turned_at, out);
    look(now, body, home, shine, dice);
  }
  now.on = lost ? now.on : go;
  now.heard = lost ? now.heard + STEPS * DT : STEPS * DT - body.late;
  for (int k = 0; k < LOOKS - SLOTS; k++) looks[k] = looks[k + SLOTS];
  float* fresh = looks + LOOKS - SLOTS;
  float shown = now.front > HEARS ? 1 : now.front / 4, old = before > HEARS ? 1 : before / 4;
  for (int k = 0; k < SLOTS; k++) fresh[k] = 0;
  fresh[0] = shown;
  fresh[1] = 1;
  fresh[2] = clamp((shown - old) * 40, -1, 1);
  fresh[4 + move] = 1;
  fresh[9] = shown * 4 < 0.05f;
}

__device__ int room_of(const Now& now, const Home& home) {
  for (const Box& door : home.door)
    if (door.x1 > 0 && gap(now.x, now.y, door) < RADIUS - 0.001f) return -1;
  for (int k = 0; k < 5; k++)
    if (home.room_of[k] >= 0 && gap(now.x, now.y, home.rect[k]) == 0) return home.room_of[k];
  return -1;
}

struct Ways {
  const unsigned short* map;
  const long long* first;
  int rows, columns;
  __device__ int cell(float at, int most) const { return clamp(floorf(at / CELL), 0, most - 1); }
  __device__ float at(int room, int i, int j) const { return map[first[room] + i * columns + j] / 1000.0f; }
  __device__ float togo(int room, const Now& now) const {
    return at(room, cell(now.x, rows), cell(now.y, columns));
  }
  __device__ int next_room(const Now& now, const Home& home) const {
    int pick = -1;
    for (int k = 0; k < home.rooms; k++)
      if (!((int)now.been >> k & 1) && (pick < 0 || togo(k, now) < togo(pick, now))) pick = k;
    return pick;
  }
  __device__ void downhill(int room, int& i, int& j) const {
    float here = at(room, i, j), steepest = 0;
    int from_i = i, from_j = j;
    for (int di = -1; di <= 1; di++) {
      for (int dj = -1; dj <= 1; dj++) {
        int a = from_i + di, b = from_j + dj;
        if ((!di && !dj) || a < 0 || b < 0 || a >= rows || b >= columns) continue;
        float drop = (here - at(room, a, b)) / sqrtf(di * di + dj * dj);
        if (drop > steepest) steepest = drop, i = a, j = b;
      }
    }
  }
};

__device__ void tell(const Now& now, const Body& body, const Home& home, const Ways& ways, float* told) {
  float c = cosf(now.heading), s = sinf(now.heading);
  float way = wind_way(now, body, now.steps * DT) - now.heading;
  int room = ways.next_room(now, home);
  float ahead = now.vx * c + now.vy * s, aside = now.vy * c - now.vx * s, backing = fmaxf(now.escape, 0) / 12;
  float motion[8] = {ahead * 10, aside * 10, now.spin / 0.3f, now.left, now.right, backing * now.side,
                     body.air * cosf(way) * 20, body.air * sinf(way) * 20};
  for (int k = 0; k < 8; k++) told[k] = motion[k];
  for (int k = 8; k < 15; k++) told[k] = 0;
  if (room >= 0) {
    told[8] = fminf(ways.togo(room, now), 8) / 4;
    int i = ways.cell(now.x, ways.rows), j = ways.cell(now.y, ways.columns), spot = 9;
    for (int step = 1; step <= 32; step++) {
      ways.downhill(room, i, j);
      if (step != 6 && step != 16 && step != 32) continue;
      float dx = (i + 0.5f) * CELL - now.x, dy = (j + 0.5f) * CELL - now.y;
      told[spot++] = dx * c + dy * s;
      told[spot++] = dy * c - dx * s;
    }
  }
  float dx[8], dy[8], far[8], square[8];
  int seen[8];
  for (int k = 0; k < 8; k++) dx[k] = cosf(now.heading + k * PI / 4), dy[k] = sinf(now.heading + k * PI / 4);
  cast<8>(now.x, now.y, dx, dy, home, (1u << (int)home.boxes) - 1, far, seen, square);
  for (int k = 0; k < 8; k++) told[15 + k] = fminf(far[k] - RADIUS, 2) / 2;
  told[23] = 1 - now.steps / now.last_step;
  told[24] = room >= 0;
}

extern "C" __global__ void fly(int crew, int looks_a_move, int starting, const long long* turn, const Home* homes,
                               const long long* first, const unsigned short* map, const Body* bodies,
                               const float* shines, const long long* moves, Now* nows, float* all_looks,
                               float* all_told, Out* outs) {
  int me = blockIdx.x * blockDim.x + threadIdx.x;
  if (me >= crew) return;
  Now now = nows[me], start = now;
  if (starting ? now.steps >= 0 : outs[me].over > 0) {
    outs[me].pay = outs[me].news = outs[me].hits = 0;
    return;
  }
  Body body = bodies[me];
  const Home home = homes[(int)now.home];
  Ways ways = {map, first + (int)now.home * 4, (int)home.rows, (int)home.columns};
  Out out = {};
  float *looks = all_looks + me * LOOKS, *told = all_told + me * TOLD;
  const float* shine = shines + me * 34;
  Dice dice = {(unsigned)*turn * 2246822519u ^ (me * 2654435769u)};
  dice.uniform();
  if (starting) {
    now.steps = start.steps = 0;
    for (int k = 0; k < LOOKS; k++) looks[k] = 0;
    one_look(now, body, home, shine, IDLE, dice, out, looks);
    start.quiet = now.quiet > 0;
    start.close = now.close;
    start.front = now.front;
    now = start;
    looks[LOOKS - SLOTS + 2] = looks[LOOKS - SLOTS + 4] = 0;
    out = {};
  } else {
    int goal = ways.next_room(now, home), all = (1 << (int)home.rooms) - 1;
    float before = goal < 0 ? 0 : ways.togo(goal, now);
    for (int k = 0; k < looks_a_move; k++) {
      one_look(now, body, home, shine, moves[me], dice, out, looks);
      int room = room_of(now, home);
      if (room >= 0 && !((int)now.been >> room & 1)) now.been += 1 << room, out.news += 1;
    }
    float closer = goal < 0 ? 0 : before - ways.togo(goal, now);
    out.pay = PAY_ROOM * out.news + PAY_METRE * closer - PAY_HIT * out.hits;
    out.over = now.steps >= now.last_step || now.been == all;
  }
  now.toss = dice.uniform() < 0.5f ? -1 : 1;
  tell(now, body, home, ways, told);
  nows[me] = now;
  outs[me] = out;
}
