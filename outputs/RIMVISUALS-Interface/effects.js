(() => {
  "use strict";

  const clamp = (value) => Math.max(0, Math.min(1, value));
  const step = (value, start, end) => clamp((value - start) / (end - start));
  const smooth = (p) => p * p * (3 - 2 * p);
  const out = (p) => 1 - (1 - p) ** 3;

  function polygon(ctx, color, points) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (const point of points.slice(1)) ctx.lineTo(...point);
    ctx.closePath();
    ctx.fill();
  }

  function ellipse(ctx, x, y, rx, ry, color, width) {
    ctx.beginPath();
    ctx.ellipse(x, y, Math.max(.1, rx), Math.max(.1, ry), 0, 0, Math.PI * 2);
    if (width) {
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.stroke();
    } else {
      ctx.fillStyle = color;
      ctx.fill();
    }
  }

  function reaperPose(age) {
    const arrival = out(step(age, 0, .40));
    const windup = out(step(age, .40, .95));
    const downswing = smooth(step(age, .95, 1.30));
    const recovery = smooth(step(age, 1.45, 1.85));
    const departure = smooth(step(age, 2.05, 2.55));
    return {
      alpha: smooth(step(age, 0, .40)) * (1 - departure),
      rise: 32 * (1 - arrival) - 16 * departure,
      angle: .17 - 1.03 * windup + 2.35 * downswing - 1.27 * recovery,
      trail: step(age, .97, 1.16) * (1 - step(age, 1.27, 1.60)),
    };
  }

  function weapon(ctx, angle) {
    ctx.save();
    ctx.rotate(angle);
    polygon(ctx, "#593d32", [[-3, 76], [4, 75], [6, -103], [-1, -106]]);
    polygon(ctx, "#ae7860", [[-3, 76], [-1, -105], [1, -97], [0, 74]]);
    polygon(ctx, "#11171c", [[-6, -109], [11, -125], [38, -133], [66, -127], [91, -108], [104, -81], [97, -70], [83, -91], [62, -102], [38, -109], [18, -108], [6, -99]]);
    polygon(ctx, "#a9b4b7", [[-5, -111], [11, -123], [38, -130], [65, -124], [88, -107], [100, -80], [83, -96], [60, -109], [38, -115], [15, -113], [4, -105]]);
    polygon(ctx, "#edf0ed", [[12, -122], [37, -128], [65, -122], [89, -104], [99, -81], [83, -101], [61, -117], [37, -123]]);
    ctx.restore();
  }

  function drawReaper(ctx, age, x, y, scale, color) {
    const pose = reaperPose(age);
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.globalAlpha = pose.alpha;
    ellipse(ctx, 0, 0, 106, 21, "#120b0e95");
    const circle = out(step(age, 0, .60));
    ellipse(ctx, 0, 0, 22 + 103 * circle, 5 + 23 * circle, color, 2);
    ctx.globalAlpha = pose.alpha * .38;
    ellipse(ctx, 0, 0, 18 + 96 * circle, 4 + 20 * circle, color, 1);
    for (let i = 0; i < 35; i++) {
      const progress = (age * .68 + i * .169) % 1;
      const angle = i * 2.39996 + age * .37;
      const radius = 21 + 90 * progress;
      ctx.globalAlpha = pose.alpha * (1 - progress) * .7;
      ctx.fillStyle = i % 3 ? color : "#e0c6ac";
      ctx.fillRect(Math.cos(angle) * radius, Math.sin(angle) * radius * .19 - progress * 120, 2 + i % 4, 2 + i % 4);
    }
    ctx.globalAlpha = pose.alpha;
    ctx.translate(0, pose.rise + Math.sin(age * 5) * 3);
    const hem = Math.sin(age * 9) * 5;
    polygon(ctx, "#15191f", [[-45,-130], [-62,-98], [-65,-57], [-52,-16], [-45,-28], [-35,-9], [-25,-18], [9,-7 + hem], [20,-17], [41,-6], [56,-21], [65,-49], [57,-105], [35,-140]]);
    polygon(ctx, "#222a31", [[-46,-128], [-48,-103], [-47,-54], [-55,-24], [-33,-34], [-22,-18], [-8,-93], [1,-132]]);
    polygon(ctx, "#0a0c10", [[13,-128], [30,-143], [55,-113], [60,-68], [43,-20], [36,-10], [18,-25], [29,-64]]);
    polygon(ctx, "#2b3036", [[-24,-133], [-40,-145], [-41,-179], [-27,-205], [19,-212], [39,-195], [42,-163], [27,-138], [7,-127]]);
    polygon(ctx, "#11151b", [[-27,-194], [12,-205], [42,-194], [45,-165], [26,-136], [-19,-132], [-33,-152]]);
    polygon(ctx, "#343941", [[-28,-196], [12,-204], [32,-193], [9,-191], [-21,-175], [-33,-153]]);
    polygon(ctx, "#07080b", [[-17,-175], [31,-184], [29,-152], [16,-140], [-17,-145]]);
    polygon(ctx, "#c9c5bb", [[-12,-170], [22,-176], [20,-154], [14,-154], [12,-146], [-5,-149], [-7,-156], [-13,-157]]);
    polygon(ctx, "#3a3433", [[-9,-164], [0,-166], [-1,-159], [-8,-158]]);
    polygon(ctx, "#3a3433", [[10,-168], [19,-169], [17,-162], [10,-161]]);
    polygon(ctx, "#2f343b", [[-30,-123], [-5,-121], [29,-100], [47,-108], [56,-97], [37,-81], [17,-85], [-16,-103]]);
    const handY = -98 + Math.sin(pose.angle) * 8;
    ctx.translate(45, handY);
    if (pose.trail > 0) {
      ctx.save();
      ctx.globalAlpha *= .75 * pose.trail;
      ctx.strokeStyle = color;
      ctx.lineWidth = 4;
      ctx.shadowColor = color;
      ctx.shadowBlur = 15;
      ctx.beginPath();
      ctx.arc(0, 0, 144, pose.angle - 2.15, pose.angle - .6);
      ctx.stroke();
      ctx.restore();
    }
    weapon(ctx, pose.angle);
    polygon(ctx, "#bdb8ac", [[-9,-6], [5,-8], [10,-2], [6,7], [-4,7], [-9,3]]);
    ctx.restore();
  }

  function drawSentinel(ctx, age, x, y, scale, color) {
    const alpha = smooth(step(age, 0, .5)) * (1 - smooth(step(age, 2.0, 2.6)));
    const raise = out(step(age, .40, 1.15)) - smooth(step(age, 1.62, 2.05));
    const flicker = .78 + Math.sin(age * 19) * .12;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.globalAlpha = alpha;
    ellipse(ctx, 0, 0, 63, 14, "#0b1017aa");
    const burst = out(step(age, 1.10, 1.63));
    if (burst > 0) {
      ctx.globalAlpha = alpha * (1 - burst) * .85;
      ellipse(ctx, 0, 0, 33 + 101 * burst, 7 + 20 * burst, color, 3);
    }
    ctx.globalAlpha = alpha;
    ctx.translate(0, 28 * (1 - out(step(age, 0, .55))));
    polygon(ctx, "#1d252d", [[-38,-137],[-60,-103],[-53,-19],[-28,-5],[-5,-15],[26,-5],[47,-23],[55,-111],[29,-135]]);
    polygon(ctx, "#3c4853", [[-34,-133],[-19,-139],[-9,-116],[-22,-55],[-41,-18],[-48,-65]]);
    polygon(ctx, "#252d35", [[-27,-184],[15,-190],[34,-175],[31,-140],[17,-129],[-16,-131],[-31,-150]]);
    polygon(ctx, "#687581", [[-27,-182],[15,-188],[31,-176],[-9,-174]]);
    polygon(ctx, "#0d141b", [[-23,-165],[29,-172],[26,-148],[-20,-145]]);
    polygon(ctx, color, [[-16,-159],[21,-165],[21,-158],[-16,-152]]);
    const lantern = [58 + 15 * raise, -72 - 85 * raise];
    polygon(ctx, "#485462", [[19,-118],[35,-122],[lantern[0]+1,lantern[1]+7],[lantern[0]-10,lantern[1]+12]]);
    ctx.translate(...lantern);
    ctx.save();
    ctx.globalAlpha = alpha * flicker * (.42 + raise * .30);
    const light = ctx.createRadialGradient(0,8,2,0,8,33+raise*19);
    light.addColorStop(0,color);
    light.addColorStop(1,"transparent");
    ellipse(ctx, 0, 8, 35 + raise * 19, 35 + raise * 19, light);
    ctx.restore();
    polygon(ctx, "#23272a", [[-13,-4],[13,-4],[10,23],[-10,23]]);
    polygon(ctx, color, [[-8,1],[8,1],[7,18],[-7,18]]);
    polygon(ctx, "#f2e5cb", [[-3,4],[3,4],[3,14],[-3,14]]);
    ctx.restore();
  }

  function drawEclipseWarden(ctx, age, x, y, scale) {
    const rise = out(step(age,0,.43));
    const burst = out(step(age,1.06,1.39));
    const dissolve = smooth(step(age,1.58,2.28));
    const build = (rise * (1 - dissolve));
    const wave = step(age,.98,1.46);
    ctx.save();
    ctx.translate(x, y + (1 - rise) * 36 * scale - dissolve * 23 * scale);
    ctx.scale(scale,scale);
    if (wave > 0 && wave < 1) {
      ctx.globalAlpha = (1 - wave) * .75;
      const radius = 38 + out(wave) * 116;
      ellipse(ctx,0,0,radius,radius * .23,"#77ebcc",2.4);
    }
    ctx.globalAlpha = build;
    ctx.translate(0,-(rise * 8 + burst * 3));
    polygon(ctx,"#16262c",[[-27,-9],[-17,-19],[18,-19],[26,-9],[20,1],[-21,1]]);
    polygon(ctx,"#314750",[[-28,-82],[-15,-89],[-8,-54],[-12,-18],[-24,-17]]);
    polygon(ctx,"#233840",[[28,-82],[15,-89],[8,-54],[12,-18],[24,-17]]);
    polygon(ctx,"#283c47",[[-31,-128],[-11,-143],[12,-143],[32,-128],[25,-77],[-25,-77]]);
    polygon(ctx,"#4f6a74",[[-44,-131],[-25,-141],[-24,-121],[-41,-112]]);
    polygon(ctx,"#597784",[[44,-131],[25,-141],[24,-121],[41,-112]]);
    polygon(ctx,"#1e3038",[[-39,-114],[-31,-117],[-32,-80],[-40,-73]]);
    polygon(ctx,"#1e3038",[[39,-114],[31,-117],[32,-80],[40,-73]]);
    polygon(ctx,"#70dbc1",[[-3,-134],[3,-134],[3,-89],[-3,-89]]);
    polygon(ctx,"#a8dbd5",[[-12,-110],[12,-110],[14,-105],[-14,-105]]);
    polygon(ctx,"#485961",[[-14,-158],[-21,-182],[-12,-188],[-6,-165],[6,-165],[12,-188],[21,-182],[14,-158]]);
    polygon(ctx,"#121e24",[[-18,-164],[18,-164],[15,-134],[-15,-134]]);
    polygon(ctx,"#97f7da",[[-11,-152],[11,-152],[9,-148],[-9,-147]]);
    for (let index = 0; index < 8; index++) {
      const angle = age * 5.9 + index * Math.PI / 4;
      const width = 23 + rise * 27 + burst * 32;
      const orbitX = Math.cos(angle) * width;
      const orbitY = -144 - burst * 26 + Math.sin(angle) * width * .27;
      ctx.globalAlpha = build * (.46 + .5 * (Math.sin(angle) + 1) / 2);
      polygon(ctx,index % 2 ? "#7ae2c6" : "#d5ffed",[[orbitX,orbitY - 6],[orbitX + 4,orbitY],[orbitX,orbitY + 6],[orbitX - 4,orbitY]]);
    }
    ctx.restore();
  }

  function drawRings(ctx, age, x, y, scale, color, count) {
    ctx.save();
    for (let i = 0; i < count; i++) {
      const p = step(age, i * .13, .83 + i * .13);
      if (p === 0 || p === 1) continue;
      ctx.globalAlpha = (1 - p) * .88;
      const radius = (20 + 110 * out(p)) * scale;
      ellipse(ctx, x, y, radius, radius * .22, color, 3 * scale);
    }
    ctx.restore();
  }

  function drawBurst(ctx, age, x, y, scale, color) {
    ctx.save();
    const p = step(age, 0, .62);
    ctx.globalAlpha = (1 - p) ** 1.5;
    ctx.fillStyle = color;
    for (let i = 0; i < 30; i++) {
      const bearing = i * 2.39996;
      const reach = (16 + 83 * out(p)) * scale * (.55 + i % 5 * .1);
      const height = (-32 - 53 * Math.sin(p * 2.1)) * scale;
      const size = (2 + i % 4) * scale;
      ctx.fillRect(x + Math.cos(bearing) * reach, y + height + Math.sin(bearing) * reach * .53, size, size);
    }
    ctx.restore();
  }

  function drawTrail(ctx, age, x, y, scale, color) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineCap = "round";
    for (let i = 0; i < 25; i++) {
      const phase = age * 4 - i * .068;
      if (phase < 0) continue;
      ctx.globalAlpha = (1 - i / 25) * (1 - step(age, .70, 1.38));
      ctx.lineWidth = (1 + (1 - i / 25) * 5) * scale;
      ctx.beginPath();
      ctx.moveTo(x + Math.sin(phase - .068) * 128 * scale, y - Math.cos(phase - .068) * 44 * scale - 78 * scale);
      ctx.lineTo(x + Math.sin(phase) * 128 * scale, y - Math.cos(phase) * 44 * scale - 78 * scale);
      ctx.stroke();
    }
    ctx.restore();
  }

  function sampleMob(ctx, x, y, scale, color = "#688d6c") {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ellipse(ctx, 0, 1, 40, 10, "#0b0d10a0");
    polygon(ctx, "#262d38", [[-24,-62], [-1,-61], [-2,0], [-24,-1]]);
    polygon(ctx, "#343d4a", [[3,-61], [25,-64], [26,-3], [3,0]]);
    polygon(ctx, "#517c7c", [[-27,-110], [25,-114], [25,-65], [-27,-63]]);
    polygon(ctx, "#334e50", [[25,-114],[34,-122],[34,-74],[25,-65]]);
    polygon(ctx, color, [[-29,-145],[23,-149],[23,-112],[-29,-110]]);
    polygon(ctx, "#435c48", [[23,-149],[34,-157],[34,-122],[23,-112]]);
    polygon(ctx, "#8aab87", [[-29,-145],[-17,-152],[34,-157],[23,-149]]);
    polygon(ctx, "#2e393c", [[-20,-133],[-8,-134],[-8,-126],[-20,-125]]);
    polygon(ctx, "#2e393c", [[6,-135],[17,-136],[17,-128],[6,-127]]);
    ctx.restore();
  }

  function silhouette(ctx, age, x, y, scale, color, style) {
    const p = step(age, 0, 1.30);
    ctx.save();
    ctx.globalAlpha = 1 - step(p, .75, 1);
    sampleMob(ctx, x, y, scale, style === "hit-color" ? color : undefined);
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    if (style === "hit-color") {
      ctx.globalAlpha = .65 * (1 - step(age, 0, .55));
      ctx.fillStyle = color;
      ctx.fillRect(-29, -149, 55, 84);
    } else {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      if (style === "target") {
        const height = -26 - 120 * (.5 - .5 * Math.cos(p * Math.PI * 2));
        ellipse(ctx, 0, height, 48, 13, color, 2);
      } else {
        const pad = 5 * out(p);
        ctx.strokeRect(-40 - pad, -158 - pad, 81 + pad * 2, 160 + pad * 2);
      }
    }
    ctx.restore();
  }

  function blockOverlay(ctx, age, x, y, scale, color) {
    const p = step(age, 0, 1.15);
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.globalAlpha = (1 - p) * .62;
    polygon(ctx, color, [[-61,-38], [15,-54], [65,-22], [-10,-4]]);
    ctx.globalAlpha = 1 - p;
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(-61,-38); ctx.lineTo(15,-54); ctx.lineTo(65,-22); ctx.lineTo(-10,-4); ctx.closePath();
    ctx.moveTo(-61,-38); ctx.lineTo(-61,-7); ctx.lineTo(-10,28); ctx.lineTo(65,9); ctx.lineTo(65,-22);
    ctx.moveTo(-10,-4); ctx.lineTo(-10,28);
    ctx.stroke();
    ctx.restore();
  }

  function trajectory(ctx, age, x, y, scale, color) {
    const p = out(step(age, 0, .70));
    ctx.save();
    ctx.globalAlpha = 1 - step(age, 1.12, 1.65);
    for (let i = 0; i <= Math.floor(24 * p); i++) {
      const t = i / 24;
      const px = x + (t * 248 - 124) * scale;
      const py = y + (-114 * Math.sin(Math.PI * t) - t * 4) * scale;
      ellipse(ctx, px, py, 2.25 * scale, 2.25 * scale, color);
    }
    if (p >= .99) ellipse(ctx, x + 124 * scale, y - 4 * scale, 16 * scale, 5 * scale, color, 2 * scale);
    ctx.restore();
  }

  function particles(ctx, age, x, y, scale, color, blood = false) {
    const life = blood ? .78 : 1.65;
    const p = age / life;
    ctx.save();
    ctx.fillStyle = color;
    for (let i = 0; i < (blood ? 22 : 32); i++) {
      const phase = blood ? p : (p + i * .079) % 1;
      const direction = i * 2.39996;
      const range = (blood ? 15 + 88 * phase : 31 + 105 * phase) * scale;
      const px = x + Math.cos(direction) * range;
      const height = blood ? 60 + 90 * phase - 121 * phase ** 2 : 7 + phase * 185;
      const py = y - height * scale + Math.sin(direction) * range * .29;
      ctx.globalAlpha = (1 - p) * (blood ? 1 - phase : Math.sin(Math.PI * phase));
      const size = (blood ? 2 + i % 5 : 2 + i % 3) * scale;
      ctx.fillRect(px, py, size, size);
    }
    ctx.restore();
  }

  function item(ctx, age, x, y, scale, color, variant, motion) {
    const appear = out(step(age, 0, .40));
    const fadeStart = motion?.fadeStart ?? .63;
    const finalOpacity = motion?.finalOpacity ?? 0;
    const fade = motion?.fade === false ? 1 : 1 - (1 - finalOpacity) * smooth(step(age, fadeStart * 1.65, 1.65));
    const grow = motion?.scale === false ? 1 : .55 + .45 * appear;
    const shrinking = motion?.scale === true && motion.shrink !== false;
    const exitScale = shrinking ? 1 - .93 * smooth(step(age, (motion.shrinkStart ?? .63) * 1.65, 1.65)) : 1;
    ctx.save();
    const lift = motion?.quiet ? 0 : 23 * appear;
    ctx.translate(x, y - (110 + lift) * scale);
    ctx.scale(scale * grow * exitScale, scale * grow * exitScale);
    if (!motion?.quiet) ctx.rotate(Math.sin(age * 4) * .16);
    ctx.globalAlpha = appear * fade;
    if (variant === "totem") {
      polygon(ctx, "#b98442", [[-24,-46],[24,-46],[24,-15],[53,-25],[61,-6],[25,18],[14,52],[-14,52],[-25,18],[-61,-6],[-53,-25],[-24,-15]]);
      polygon(ctx, "#ead296", [[-19,-40],[19,-40],[19,-10],[48,-20],[52,-10],[20,10],[10,42],[-10,42],[-20,10],[-52,-10],[-48,-20],[-19,-10]]);
      ctx.fillStyle = color;
      ctx.fillRect(-14,-31,9,10); ctx.fillRect(5,-31,9,10);
    } else {
      polygon(ctx, "#202329", [[-37,21],[0,4],[37,21],[0,40]]);
      polygon(ctx, color, [[-29,-15],[0,-56],[29,-15],[0,23]]);
      polygon(ctx, "#eae1eaba", [[0,-54],[29,-15],[0,23]]);
      if (variant === "anchor") {
        polygon(ctx, "#282a2e", [[-40,-10],[0,-25],[40,-10],[40,20],[0,41],[-40,20]]);
        polygon(ctx, color, [[-27,-11],[0,-21],[27,-11],[0,0]]);
      }
    }
    ctx.restore();
    if (!motion?.quiet) particles(ctx, age, x, y, scale, color);
  }

  function wardrobe(ctx, age, x, y, scale, color, style) {
    const fade = 1 - step(age, 1.52, 2.15);
    ctx.save();
    ctx.globalAlpha = smooth(step(age, 0, .22)) * fade;
    if (style === "rabbit" || style === "models") {
      ctx.translate(x, y + Math.sin(age * 11) * 8 * scale);
      ctx.scale(scale, scale);
      ellipse(ctx, 0, 4, 42, 9, "#13141886");
      polygon(ctx, color, [[-28,-63],[21,-66],[25,-12],[-24,-10]]);
      polygon(ctx, color, [[-34,-99],[29,-101],[31,-61],[-33,-60]]);
      const sway = Math.sin(age * 11) * 6;
      polygon(ctx, "#ece8dd", [[-26,-97],[-30+sway,-141],[-18+sway,-144],[-13,-98]]);
      polygon(ctx, "#ece8dd", [[11,-101],[12+sway,-141],[25+sway,-143],[24,-100]]);
      polygon(ctx, "#d6aba1", [[-23+sway,-132],[-19+sway,-134],[-16,-104],[-22,-103]]);
      polygon(ctx, "#d6aba1", [[16+sway,-134],[22+sway,-134],[21,-105],[16,-104]]);
      ctx.fillStyle = "#23262d";
      ctx.fillRect(-20,-87,7,7); ctx.fillRect(13,-88,7,7); ctx.fillRect(-5,-80,9,5);
      polygon(ctx, "#efebe3", [[-33,-19],[-11,-19],[-10,0],[-33,1]]);
      polygon(ctx, "#efebe3", [[7,-19],[29,-20],[30,-1],[8,0]]);
    } else {
      sampleMob(ctx, x, y, scale, "#9b806e");
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      if (style === "hat") {
        polygon(ctx, "#443a31", [[-57,-147],[-3,-178],[57,-153],[4,-138]]);
        polygon(ctx, color, [[-50,-148],[-3,-175],[51,-153],[3,-141]]);
      } else {
        ctx.globalAlpha *= .7 + .3 * Math.sin(age * 8);
        polygon(ctx, color, [[-31,-111],[24,-114],[31,-68],[21,-61],[-24,-62]]);
        polygon(ctx, color, [[-30,-148],[24,-150],[26,-133],[-30,-132]]);
      }
    }
    ctx.restore();
  }

  function characterVariant(ctx, age, x, y, scale, accent, variant) {
    const opacity = smooth(step(age, 0, .22)) * (1 - smooth(step(age, 1.9, 2.45)));
    const sway = Math.sin(age * 8);
    ctx.save();
    ctx.translate(x + 22 * sway * scale, y);
    ctx.scale(scale, scale);
    ctx.globalAlpha = opacity;
    ellipse(ctx, 0, 3, 42, 10, "#17171b85");
    ctx.translate(0, -Math.abs(sway) * 7);

    if (variant === "timber") {
      polygon(ctx, "#63412b", [[-23,-67],[-5,-68],[-5,-1],[-23,0]]);
      polygon(ctx, "#755038", [[6,-68],[24,-70],[25,-2],[7,-1]]);
      polygon(ctx, "#a2784e", [[-31,-138],[27,-143],[29,-54],[-30,-51]]);
      polygon(ctx, "#725132", [[27,-143],[42,-153],[44,-65],[29,-54]]);
      polygon(ctx, "#bc9564", [[-31,-138],[-15,-149],[42,-153],[27,-143]]);
      polygon(ctx, "#c0956a", [[-28,-187],[26,-191],[27,-136],[-29,-131]]);
      polygon(ctx, "#886444", [[26,-191],[40,-201],[42,-149],[27,-136]]);
      polygon(ctx, "#d4a97b", [[-28,-187],[-13,-198],[40,-201],[26,-191]]);
      ctx.fillStyle = "#3b2e28";
      ctx.fillRect(-16,-171,8,10); ctx.fillRect(9,-173,8,10); ctx.fillRect(-10,-150,19,4);
      ctx.fillRect(-20,-123,3,38); ctx.fillRect(16,-114,2,48);
      ctx.strokeStyle = "#624630";
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.moveTo(33,-76); ctx.lineTo(62,-113+15*sway);
      ctx.stroke();
    } else {
      const teal = variant === "teal";
      const hair = teal ? "#428985" : "#644b65";
      const dress = teal ? "#344248" : "#4b3c55";
      polygon(ctx, "#242731", [[-18,-49],[-4,-49],[-5,-1],[-23,0]]);
      polygon(ctx, "#30323d", [[4,-49],[18,-49],[24,-1],[6,0]]);
      polygon(ctx, dress, [[-23,-107],[23,-108],[32,-46],[-32,-44]]);
      polygon(ctx, teal ? "#52767a" : "#826078", [[-23,-104],[19,-107],[25,-81],[-26,-79]]);
      polygon(ctx, "#d4ab98", [[-25,-153],[23,-157],[24,-111],[-25,-107]]);
      polygon(ctx, hair, [[-27,-158],[26,-162],[29,-140],[11,-147],[2,-138],[-9,-146],[-27,-133]]);
      ctx.fillStyle = "#31333c";
      ctx.fillRect(-15,-132,8,7); ctx.fillRect(9,-134,8,7);
      if (teal) {
        polygon(ctx, "#336c6b", [[-28,-149],[-37,-146],[-58+sway*7,-66],[-40,-60]]);
        polygon(ctx, "#4c9c96", [[27,-151],[38,-149],[58+sway*7,-67],[40,-61]]);
      } else {
        polygon(ctx, "#b89077", [[-25,-111],[22,-114],[18,-100],[-15,-96]]);
        polygon(ctx, "#b89077", [[14,-102],[35+sway*7,-84],[33,-73],[11,-94]]);
        polygon(ctx, "#ae7889", [[-29,-150],[-20,-154],[-15,-145],[-24,-139]]);
      }
      ctx.fillStyle = accent;
      ctx.fillRect(-3,-103,6,25);
    }
    ctx.restore();
  }

  function handMotion(ctx, age, x, y, scale, color, swing) {
    const beat = out(step(age, .14, .50)) - smooth(step(age, .61, 1.20));
    ctx.save();
    ctx.translate(x + (90 - 86 * beat) * scale, y - (4 + 68 * beat) * scale);
    ctx.scale(scale, scale);
    ctx.rotate(.48 - (swing ? 1.20 : .40) * beat);
    ctx.globalAlpha = out(step(age, 0, .23)) * (1 - step(age, 1.29, 1.65));
    polygon(ctx, "#252b34", [[-17,64],[45,59],[48,9],[-15,10]]);
    polygon(ctx, color, [[-23,16],[33,11],[32,-20],[-23,-18]]);
    polygon(ctx, "#755646", [[-4,-11],[3,-12],[4,-31],[-2,-31]]);
    polygon(ctx, "#b6c9ca", [[-3,-26],[4,-26],[4,-99],[-2,-109],[-8,-99],[-8,-26]]);
    ctx.restore();
  }

  function screenGlow(ctx, age, strength, color, opacity) {
    const {width, height} = ctx.canvas.getBoundingClientRect();
    const life = smooth(step(age, 0, .26)) * (1 - smooth(step(age, .96, 1.60)));
    ctx.save();
    ctx.globalAlpha = life * opacity * .52;
    const glow = ctx.createRadialGradient(width*.50, height*.48, height*.16 / strength, width*.50, height*.48, width*.61);
    glow.addColorStop(0, "transparent");
    glow.addColorStop(1, color);
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  }

  function hitMarker(ctx, age, x, y, scale, color) {
    const gap = (8 + 3 * out(step(age, 0, .12))) * scale;
    ctx.save();
    ctx.globalAlpha = 1 - smooth(step(age, .06, .24));
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.7 * scale;
    ctx.lineCap = "round";
    ctx.beginPath();
    for (const dx of [-1, 1]) for (const dy of [-1, 1]) {
      ctx.moveTo(x + dx * gap, y + dy * gap);
      ctx.lineTo(x + dx * (gap + 6 * scale), y + dy * (gap + 6 * scale));
    }
    ctx.stroke();
    ctx.restore();
  }

  function damageTint(ctx, age, _x, _y, scale, color, options) {
    const {width, height} = ctx.canvas.getBoundingClientRect();
    const opacity = .48 * (options?.intensity ?? .8) * (1 - smooth(step(age, .02, .44)));
    const half = Math.min(width, height) * .31 / scale;
    const glow = ctx.createRadialGradient(width / 2, height / 2, half, width / 2, height / 2, Math.hypot(width, height) * .51);
    glow.addColorStop(0, "transparent");
    glow.addColorStop(1, color);
    ctx.save();
    ctx.globalAlpha = opacity;
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  }

  // Previews follow the datapack timelines tick for tick (20 ticks per second).
  function drawShahed(ctx, age, x, y, scale) {
    const tick = age * 20;
    const impact = 15;
    const position = (t) => {
      const f = (Math.max(0, Math.min(14, t - 1)) / 13) ** 1.55;
      return [x - (1 - f) * 190 * scale, y - 28 * scale - (1 - f) * 150 * scale];
    };
    const [dx, dy] = [190, 150];
    const angle = Math.atan2(dy, dx);
    ctx.save();
    for (let back = 1; back <= 12; back++) {                    // дымный след по пройденным точкам
      const t = tick - back;
      if (t < 1 || t > impact) continue;
      const [px, py] = position(t);
      ctx.globalAlpha = Math.max(0, .5 - back * .04);
      ctx.fillStyle = back < 3 ? "#ffb25a" : "#8d8d8d";
      ctx.beginPath(); ctx.arc(px - Math.cos(angle) * 16 * scale, py - Math.sin(angle) * 16 * scale, (3 + back * .6) * scale, 0, 7); ctx.fill();
    }
    if (tick < impact) {
      const [px, py] = position(tick);
      ctx.globalAlpha = 1;
      ctx.translate(px, py);
      ctx.rotate(angle + Math.sin(tick * .95) * .12 * (1 - tick / 15));
      ctx.scale(scale, scale);
      polygon(ctx, "#5f604f", [[-16, -16], [-14, -19], [-8, -3], [-8, 3], [-14, 19], [-16, 16]]);   // шайбы и задний край
      polygon(ctx, "#96927c", [[-14, -20], [24, -2], [24, 2], [-14, 20]]);                          // дельта-крыло
      polygon(ctx, "#76766a", [[-14, -20], [-4, -14], [24, -2], [10, -2]]);
      polygon(ctx, "#a29e86", [[-19, -2.5], [27, -2.5], [27, 2.5], [-19, 2.5]]);                    // фюзеляж
      polygon(ctx, "#b03028", [[27, -2], [34, 0], [27, 2]]);                                        // боевая часть
      ctx.strokeStyle = "#3a3e42"; ctx.lineWidth = 1.6;                                             // винт
      const spin = tick * 1.2;
      ctx.beginPath(); ctx.moveTo(-21, Math.sin(spin) * 9); ctx.lineTo(-21, -Math.sin(spin) * 9); ctx.stroke();
    } else {
      const since = (tick - impact) / 21;
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      const flash = 1 - step(since, 0, .35);
      if (flash > 0) { ctx.globalAlpha = flash; ctx.fillStyle = "#ffcf7a"; ctx.beginPath(); ctx.arc(0, -26, 12 + out(step(since, 0, .3)) * 46, 0, 7); ctx.fill(); }
      const ring = step(since, .05, .6);
      if (ring > 0 && ring < 1) { ctx.globalAlpha = (1 - ring) * .8; ellipse(ctx, 0, 0, 14 + out(ring) * 80, 5 + out(ring) * 20, "#ff9a3a", 3); }
      for (let puff = 0; puff < 9; puff++) {                    // дымный столб
        const life = since * 2.4 - puff * .13;
        if (life < 0 || life > 1.2) continue;
        ctx.globalAlpha = Math.max(0, (1 - life / 1.2) * .55);
        ctx.fillStyle = puff % 3 === 0 ? "#6f6f6f" : "#444";
        ctx.beginPath(); ctx.arc(Math.sin(puff * 2.1) * 12, -10 - life * 60, 7 + life * 11, 0, 7); ctx.fill();
      }
    }
    ctx.restore();
  }

  function drawOvulation(ctx, age, x, y, scale) {
    const tick = age * 20;
    const rise = out(step(tick, 1, 11));
    const beats = [12, 20, 28].reduce((sum, start) => sum + Math.sin(Math.PI * clamp((tick - start) / 5)) * .13, 0);
    const squeeze = step(tick, 34, 37) * .2;
    const burst = out(step(tick, 37, 40));
    const gone = smooth(step(tick, 40, 46));
    const cy = y - (rise * 70 + 12 + burst * 8) * scale;
    ctx.save();
    ctx.translate(x, cy);
    ctx.scale(scale, scale);
    const grow = (.1 + .9 * rise) * (1 + beats - squeeze) * (1 + burst * .9);
    const alpha = 1 - gone;
    if (tick > 36) {
      const wave = step(tick, 37, 55);
      ctx.globalAlpha = (1 - wave) * .8;
      ellipse(ctx, 0, 82, 20 + out(wave) * 110, 6 + out(wave) * 28, "#f2c777", 2.6);
    }
    ctx.globalAlpha = alpha;
    const halo = 30 * (.8 + burst * 1.9) * (1 + beats * .4);
    for (let index = 0; index < 14; index++) {                   // корона: кольцо клеток вокруг
      const a = tick * .16 + index * Math.PI * 2 / 14;
      ctx.fillStyle = index % 2 ? "#f0c46e" : "#f7ece8";
      ctx.fillRect(Math.cos(a) * halo - 3, Math.sin(a) * halo * .36 - 3, 6, 6);
    }
    const radius = 22 * grow;
    const shell = ctx.createRadialGradient(-radius * .3, -radius * .3, 2, 0, 0, radius);
    shell.addColorStop(0, "#fff6f1"); shell.addColorStop(1, "#d9bfc0");
    ctx.fillStyle = shell; ctx.beginPath(); ctx.arc(0, 0, radius, 0, 7); ctx.fill();
    ctx.strokeStyle = "#f0c46e"; ctx.lineWidth = 2; ctx.stroke();
    const core = (8 + Math.sin(Math.PI * clamp((tick - 12) / 4)) * 2 * (tick < 32 ? 1 : 0) + burst * 6) * (1 - gone * .6);
    ctx.fillStyle = "#e8869f"; ctx.beginPath(); ctx.arc(0, 0, core, 0, 7); ctx.fill();
    ctx.fillStyle = "#f2c777"; ctx.beginPath(); ctx.arc(0, 0, core * .45, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
    if (tick > 37) {                                             // лепестки и искры после разрыва
      for (let index = 0; index < 22; index++) {
        const life = (tick - 37) / 22 - index * .01;
        if (life < 0 || life > 1) continue;
        const a = index * 2.399;
        const r = out(life) * (46 + (index % 5) * 11);
        ctx.globalAlpha = 1 - life;
        ctx.fillStyle = index % 3 ? "#f3a6bb" : "#fff1c7";
        ctx.fillRect(Math.cos(a) * r - 2, Math.sin(a) * r * .8 + life * life * 40 - 2, index % 3 ? 5 : 3, index % 3 ? 3 : 3);
      }
    }
    ctx.restore();
  }

  function drawPrison(ctx, age, x, y, scale) {
    const tick = age * 20;
    const arrive = [9, 10, 11, 12, 13, 14];
    const lift = step(tick, 18, 26) * 9;
    const spin = .6 + (tick > 18 ? 3.8 * (step(tick, 18, 34) ** 1.35) : 0);
    const crush = tick >= 34 ? .55 - step(tick, 34, 37) * .38 : tick >= 24 ? 1 - .45 * step(tick, 24, 34) ** 1.4 : 1;
    const half = 36 * crush;
    ctx.save();
    ctx.translate(x, y - (48 + lift) * scale);
    ctx.scale(scale, scale);
    if (tick > 36) {
      const wave = step(tick, 37, 45);
      ctx.globalAlpha = 1 - wave;
      ellipse(ctx, 0, 48, 20 + out(wave) * 110, 6 + out(wave) * 28, "#9a78ff", 2.6);
      for (let index = 0; index < 18; index++) {
        const a = index * 2.399, r = out(wave) * (30 + (index % 4) * 12);
        ctx.fillStyle = index % 2 ? "#b9a2ff" : "#ece3ff";
        ctx.fillRect(Math.cos(a) * r - 2, Math.sin(a) * r * .8 - 2, 4, 4);
      }
      ctx.restore();
      return;
    }
    const tilt = .42, cy = Math.cos(spin), sy = Math.sin(spin), ct = Math.cos(tilt), st = Math.sin(tilt);
    const project = ([px, py, pz]) => {
      const x1 = px * cy + pz * sy, z1 = -px * sy + pz * cy;
      return [x1, py * ct - z1 * st, py * st + z1 * ct];
    };
    const normals = [[0, 0, 1], [1, 0, 0], [0, 0, -1], [-1, 0, 0], [0, 1, 0], [0, -1, 0]];
    const faces = normals.map((n, index) => {
      const fly = 1 - out(step(tick, 1, arrive[index]));
      const dist = half * (1 + fly * 2.4);
      const u = n[1] ? [1, 0, 0] : [n[2], 0, -n[0]], v = n[1] ? [0, 0, 1] : [0, 1, 0];
      const twist = (index % 2 ? 1 : -1) * fly * .7;
      const rot = (a, b) => [a * Math.cos(twist) - b * Math.sin(twist), a * Math.sin(twist) + b * Math.cos(twist)];
      const corner = (su, sv, k = 1) => {
        const [ru, rv] = rot(su * half * k, sv * half * k);
        return project([n[0] * dist + u[0] * ru + v[0] * rv, n[1] * dist + u[1] * ru + v[1] * rv, n[2] * dist + u[2] * ru + v[2] * rv]);
      };
      return {index, n, fly, corner, depth: project([n[0] * dist, n[1] * dist, n[2] * dist])[2]};
    }).sort((p, q) => p.depth - q.depth);
    for (const face of faces) {
      const shade = face.n[1] > 0 ? "#3a2d63" : face.n[1] < 0 ? "#120c22" : "#241b3f";
      ctx.globalAlpha = 1 - face.fly * .45;
      const quad = (k, color) => polygon(ctx, color, [face.corner(-1, -1, k), face.corner(1, -1, k), face.corner(1, 1, k), face.corner(-1, 1, k)].map(p => [p[0], p[1]]));
      quad(1, "#7662a8"); quad(.9, shade);
      const bar = (w, h, color) => polygon(ctx, color, [face.corner(-w, -h), face.corner(w, -h), face.corner(w, h), face.corner(-w, h)].map(p => [p[0], p[1]]));
      bar(.09, .62, "#aa82ff"); bar(.62, .09, "#aa82ff"); bar(.2, .2, "#7662a8");
    }
    const frame = out(step(tick, 15, 19));
    if (frame > 0) {                                              // рама печати: двенадцать рёбер
      ctx.globalAlpha = frame; ctx.strokeStyle = "#b6a0f0"; ctx.lineWidth = 2.6;
      const k = (1.5 - .5 * frame) * half * 1.03;
      const pts = [];
      for (const a of [-1, 1]) for (const b of [-1, 1]) for (const c of [-1, 1]) pts.push(project([a * k, b * k, c * k]));
      const edges = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
      ctx.beginPath(); for (const [i, j] of edges) { ctx.moveTo(pts[i][0], pts[i][1]); ctx.lineTo(pts[j][0], pts[j][1]); } ctx.stroke();
    }
    ctx.restore();
  }

  const effects = {
    reaper: {duration: 2.55, draw: drawReaper},
    sentinel: {duration: 2.60, draw: drawSentinel},
    "eclipse-warden": {duration:2.30, draw:drawEclipseWarden},
    shahed: {duration:1.85, draw:drawShahed},
    ovulation: {duration:2.9, draw:drawOvulation},
    prison: {duration:2.3, draw:drawPrison},
    jump: {duration: 1.12, draw: (...args) => drawRings(...args, 3)},
    hit: {duration: .62, draw: drawBurst},
    "hit-marker": {duration:.24, draw:hitMarker},
    "damage-tint": {duration:.44, draw:damageTint},
    mace: {duration: 1.10, draw: (...args) => { drawRings(...args, 3); drawBurst(...args); }},
    trails: {duration: 1.38, draw: drawTrail},
    blood: {duration: .78, draw: (...args) => particles(...args, true)},
    particles: {duration: 1.65, draw: particles},
    "hit-color": {duration: 1.30, draw: (...args) => silhouette(...args, "hit-color")},
    "hit-box": {duration: 1.30, draw: (...args) => silhouette(...args, "box")},
    target: {duration: 1.30, draw: (...args) => silhouette(...args, "target")},
    block: {duration: 1.15, draw: blockOverlay},
    prediction: {duration: 1.65, draw: trajectory},
    rabbit: {duration: 2.15, draw: (...args) => wardrobe(...args, "rabbit")},
    timber: {duration: 2.45, draw: (...args) => characterVariant(...args, "timber")},
    teal: {duration: 2.45, draw: (...args) => characterVariant(...args, "teal")},
    wanderer: {duration: 2.45, draw: (...args) => characterVariant(...args, "wanderer")},
    hat: {duration: 2.15, draw: (...args) => wardrobe(...args, "hat")},
    armor: {duration: 2.15, draw: (...args) => wardrobe(...args, "armor")},
    hands: {duration: 1.65, draw: (...args) => handMotion(...args, false)},
    swing: {duration: 1.65, draw: (...args) => handMotion(...args, true)},
    offhand: {duration: 1.65, draw(ctx, age, x, y, scale, color) {
      ctx.save();
      ctx.translate(2 * x, 0);
      ctx.scale(-1, 1);
      handMotion(ctx, age, x, y, scale, color, true);
      ctx.restore();
    }},
    totem: {duration: 1.65, draw: (ctx, age, x, y, scale, color, motion) => item(ctx, age, x, y, scale, color, "totem", motion)},
    anchor: {duration: 1.65, draw: (ctx, age, x, y, scale, color) => item(ctx, age, x, y, scale, color, "anchor")},
    crystal: {duration: 1.65, draw: (ctx, age, x, y, scale, color) => item(ctx, age, x, y, scale, color, "crystal")},
    fog: {duration: 1.60, draw: (ctx, age, x, y, scale, color) => screenGlow(ctx, age, scale, color, .92)},
    apple: {duration: 1.60, draw: (ctx, age, x, y, scale, color) => screenGlow(ctx, age, scale, color, .90)},
  };

  function createEffects(canvas) {
    const ctx = canvas.getContext("2d");
    const scenes = [];
    let frame = 0;
    let width = 0;
    let height = 0;
    let sceneLimit = 24;
    let pixelLimit = 2;

    function resize() {
      const bounds = canvas.getBoundingClientRect();
      width = bounds.width;
      height = bounds.height;
      const dpr = Math.min(pixelLimit, window.devicePixelRatio || 1);
      const nextWidth = Math.round(width * dpr);
      const nextHeight = Math.round(height * dpr);
      if (canvas.width !== nextWidth) canvas.width = nextWidth;
      if (canvas.height !== nextHeight) canvas.height = nextHeight;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function render(now) {
      frame = 0;
      ctx.clearRect(0, 0, width, height);
      for (let i = scenes.length - 1; i >= 0; i--) {
        const scene = scenes[i];
        const age = Math.max(0, now - scene.start) / (1000 * scene.duration);
        if (age >= scene.effect.duration) {
          scenes.splice(i, 1);
          continue;
        }
        const scale = Math.min(1.65, Math.max(.60, width / 900));
        scene.draw(ctx, age, scene.x * width, scene.y * height, scale * scene.size, scene.color);
      }
      if (scenes.length) frame = requestAnimationFrame(render);
    }

    new ResizeObserver(resize).observe(canvas);
    return {
      configure({scenes: limit, pixels}) {
        if (sceneLimit === limit && pixelLimit === pixels) return;
        sceneLimit = limit;
        pixelLimit = pixels;
        if (scenes.length > sceneLimit) scenes.splice(0, scenes.length - sceneLimit);
        resize();
      },
      durationMs(id, multiplier) {
        return (effects[id]?.duration ?? 0) * multiplier * 1000;
      },
      play(id, {x = .53, y = .71, color = "#e04c44", size = 1, duration = 1, source = id, motion} = {}) {
        if (!Object.hasOwn(effects, id)) return false;
        resize();
        if (scenes.length >= sceneLimit) scenes.shift();
        const effect = effects[id];
        const draw = motion ? (...args) => effect.draw(...args, motion) : effect.draw;
        scenes.push({source, effect, draw, start: performance.now(), x: clamp(x), y: clamp(y), color, size, duration});
        if (!frame) frame = requestAnimationFrame(render);
        return true;
      },
      clear(id) {
        for (let i = scenes.length - 1; i >= 0; i--) {
          if (!id || scenes[i].source === id) scenes.splice(i, 1);
        }
        if (!scenes.length) {
          cancelAnimationFrame(frame);
          frame = 0;
          ctx.clearRect(0, 0, width, height);
        }
      },
    };
  }

  window.createRIMVISUALSEffects = createEffects;
})();
