(() => {
  "use strict";

  const mod = (i, count) => ((i % count) + count) % count;
  const tint = (hex, factor) => {
    const rgb = Number.parseInt(hex.slice(1), 16);
    return `rgb(${[16, 8, 0].map((shift) => Math.min(255, Math.round((rgb >> shift & 255) * factor))).join(",")})`;
  };

  function fill(ctx, color, points) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (const point of points.slice(1)) ctx.lineTo(...point);
    ctx.closePath();
    ctx.fill();
  }

  function mikuModel(cuboid) {
    const hair = "#32b6b0";
    const hairShade = "#188e95";
    const hairLight = "#6dded3";
    const fabric = "#30323c";
    const skin = "#f0cbbd";
    const collar = "#666d79";
    const dark = "#263039";
    const accent = "#bd5374";

    const tails = [
      [[-8.52,20.25,.57,4.72,5.83,4.24],[-9.02,15.93,.31,4.54,4.63,3.86],[-9.14,10.67,.70,4.09,5.55,3.75],[-8.95,7.85,1.04,3.25,3.17,3.16],[-8.45,6.58,1.22,2.44,1.65,2.49]],
      [[3.48,19.92,.59,4.67,6.11,4.29],[4.35,15.34,.51,4.39,4.86,4.02],[5.10,10.44,.98,4.20,5.24,3.64],[5.95,7.33,1.25,3.71,3.48,3.27],[6.85,5.91,1.49,2.39,1.89,2.53]],
    ];
    for (const tail of tails) {
      for (const [index,segment] of tail.entries()) {
        cuboid(...segment,index > 2 ? "#25a2a5" : hair,[
          [.14,.06,.13,.83,hairShade],[.36,.08,.14,.78,hairLight],[.68,.17,.09,.68,"#33c2ba"],
        ]);
      }
    }

    for (const x of [-3.45,.26]) {
      cuboid(x,.02,2.44,3.17,1.29,4.50,dark,[[0,.72,1,.22,hairShade]]);
      cuboid(x,.97,1.92,3.15,8.06,3.88,fabric,[[.12,.07,.13,.80,"#404857"],[0,0,1,.06,hair]]);
      cuboid(x,8.99,1.94,3.12,1.63,3.84,skin);
    }
    cuboid(-4.28,10.23,2.23,8.55,.77,4.61,hairShade);
    cuboid(-4.11,10.93,2.18,8.21,2.65,4.42,dark,[
      [.05,.05,.13,.86,"#3d4550"],[.37,.05,.08,.86,"#1f2933"],[.68,.05,.11,.86,"#3d4550"],
    ]);
    cuboid(-3.85,13.55,2.22,7.64,6.32,4.54,"#a6aab1",[
      [.04,.04,.36,.11,collar],[.61,.04,.34,.11,collar],
      [.03,.20,.09,.71,"#7d838f"],[.88,.20,.09,.71,"#7d838f"],
      [.43,.09,.15,.62,hairShade],[.39,.67,.23,.14,hair],
      [.76,.38,.10,.07,"#efd19f"],[.09,.91,.81,.055,hairShade],
    ]);

    for (const x of [-6.27,3.90]) {
      cuboid(x,16.68,2.08,2.22,3.06,3.53,skin);
      cuboid(x-.17,11.35,2.33,2.56,5.76,3.94,fabric,[
        [.02,.03,.95,.11,hairShade],[.13,.37,.24,.24,"#4c6670"],
        [.14,.42,.20,.054,hairLight],[.14,.50,.13,.045,accent],
      ]);
      cuboid(x-.17,10.55,2.35,2.56,.91,3.92,"#384051",[[0,.76,1,.17,hair]]);
    }

    cuboid(-4.03,19.68,3.85,8.04,7.63,7.64,skin,[
      [.13,.44,.25,.22,"#f6ece4"],[.62,.44,.25,.22,"#f6ece4"],
      [.15,.43,.24,.065,"#253441"],[.61,.43,.25,.065,"#253441"],
      [.22,.47,.15,.20,"#258e91"],[.64,.47,.15,.20,"#258e91"],
      [.26,.47,.066,.095,"#173d52"],[.67,.47,.066,.095,"#173d52"],
      [.24,.49,.044,.053,"#f8ffff"],[.66,.49,.044,.053,"#f8ffff"],
      [.07,.68,.12,.055,"#db9295"],[.82,.68,.12,.055,"#db9295"],
      [.44,.78,.13,.041,"#9a696e"],
    ]);
    cuboid(-4.17,26.19,4.12,8.34,1.73,7.93,hair,[
      [.04,.15,.15,.66,hairLight],[.27,.09,.20,.70,"#50cfc7"],[.62,.14,.11,.71,hairLight],
    ]);
    cuboid(-4.15,23.90,4.01,1.71,2.64,.62,hairShade,[[.24,.15,.25,.7,hairLight]]);
    cuboid(-2.63,24.59,4.03,2.73,2.03,.68,hair,[[.14,.14,.22,.70,hairLight]]);
    cuboid(-.08,23.89,4.05,1.75,2.71,.68,hair,[[.29,.16,.23,.68,hairLight]]);
    cuboid(1.55,24.60,4.01,2.65,2.01,.62,hairShade,[[.24,.18,.23,.65,hairLight]]);
    cuboid(3.24,22.68,4.00,.93,2.99,.69,hair,[[.20,.06,.25,.79,hairLight]]);
    for (const x of [-4.81,3.98]) {
      cuboid(x,24.15,1.57,.87,2.72,1.75,fabric,[[.16,.16,.62,.66,accent]]);
    }
  }

  function paintCharacter(skinPreview = null) {
    const canvas = document.getElementById("character");
    canvas.width = 960;
    canvas.height = 1000;
    const ctx = canvas.getContext("2d");
    ctx.scale(2, 2);
    const yaw = .49;
    const pitch = .22;
    const scale = 11.75;
    const faces = [];
    const origin = [240, 379];
    const project = (x, y, z) => {
      const forward = x * Math.sin(yaw) + z * Math.cos(yaw);
      return [
        origin[0] + scale * (x * Math.cos(yaw) - z * Math.sin(yaw)),
        origin[1] + scale * (forward * Math.sin(pitch) - y * Math.cos(pitch)),
      ];
    };
    const depthAt = (x, y, z) => (x * Math.sin(yaw) + z * Math.cos(yaw)) * Math.cos(pitch) + y * Math.sin(pitch);

    function face(x, y, z, u, v, color, light, details = [], maps = []) {
      const at = (a, b) => [x + u[0] * a + v[0] * b, y + u[1] * a + v[1] * b, z + u[2] * a + v[2] * b];
      const depth = depthAt(...at(.5, .5));
      faces.push({at, color, light, details, depth, maps});
    }

    function cuboid(x, y, z, w, h, d, color, marks = []) {
      face(x, y + h, z, [w, 0, 0], [0, -h, 0], color, .97, marks);
      face(x + w, y + h, z - d, [0, 0, d], [0, -h, 0], color, .69);
      face(x, y + h, z - d, [w, 0, 0], [0, 0, d], color, 1.16);
    }

    function skinned(x, y, z, w, h, d, texWidth, texHeight, texDepth, locations, mirror = false) {
      const maps = (axis,dx,dy,tw,th) => locations.filter(Boolean).map(([u,v]) => [u+dx,v+dy,tw,th,axis && mirror]);
      face(x, y+h, z, [w,0,0], [0,-h,0], "#24272a", .96, [],maps(true,texDepth,texDepth,texWidth,texHeight));
      face(x+w,y+h,z-d,[0,0,d],[0,-h,0],"#24272a",.73,[],maps(false,texDepth+texWidth,texDepth,texDepth,texHeight));
      face(x,y+h,z-d,[w,0,0],[0,0,d],"#24272a",1.12,[],maps(true,texDepth,0,texWidth,texDepth));
    }

    cuboid(-11, -4.8, 10, 22, 4.8, 20, "#37383b");
    cuboid(-10, -.37, 9, 20, .36, 18, "#4b4b4c");
    if (skinPreview) {
      const modern = skinPreview.height === 64;
      const arm = skinPreview.slim && modern ? 3 : 4;
      skinned(-4,0,2,4,10,4,4,12,4,[[0,16],modern && [0,32]]);
      skinned(0,0,2,4,10,4,4,12,4,[modern ? [16,48] : [0,16],modern && [0,48]],!modern);
      skinned(-4,10,2.2,8,9,4.4,8,12,4,[[16,16],modern && [16,32]]);
      skinned(-4-arm,7,2,arm,11.8,4,arm,12,4,[[40,16],modern && [40,32]]);
      skinned(4,7,2,arm,11.8,4,arm,12,4,[modern ? [32,48] : [40,16],modern && [48,48]],!modern);
      skinned(-4,19,4,8,8,8,8,8,8,[[0,0],[32,0]]);
    } else {
      mikuModel(cuboid);
    }

    function tile(face, color, a, b, w, h) {
      fill(ctx, color, [[a,b], [a+w,b], [a+w,b+h], [a,b+h]].map(([s,t]) => project(...face.at(s,t))));
    }

    faces.sort((a, b) => a.depth - b.depth);
    for (const surface of faces) {
      tile(surface, tint(surface.color, surface.light), 0, 0, 1, 1);
      if (surface.maps.length) {
        for (const [u,v,w,h,mirror] of surface.maps) {
          for (let row=0; row<h; row++) for (let col=0; col<w; col++) {
            const offset = ((v+row)*64+u+(mirror ? w-1-col : col))*4;
            const rgba = skinPreview.pixels.subarray(offset,offset+4);
            if (!rgba[3]) continue;
            const rgb = [rgba[0],rgba[1],rgba[2]].map(value => Math.min(255,Math.round(value*surface.light)));
            tile(surface,`rgba(${rgb.join(",")},${rgba[3]/255})`,col/w,row/h,(1.035)/w,(1.035)/h);
          }
        }
        continue;
      }
      for (let n = 0; n < 22; n++) {
        const col = mod(n * 7 + Math.floor(surface.depth * 3), 13);
        const row = mod(n * 5 + Math.floor(surface.depth * 2), 13);
        tile(surface, tint(surface.color, surface.light * (n % 3 === 0 ? 1.09 : .95)), col / 13, row / 13, 1 / 13, 1 / 13);
      }
      for (const [a,b,w,h,color] of surface.details) tile(surface, tint(color, surface.light), a,b,w,h);
    }
  }

  function paintCourtyard(canvas) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height || getComputedStyle(canvas).display === "none") return;
    canvas.width = Math.round(rect.width);
    canvas.height = Math.round(rect.height);
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    const horizon = h * .52;
    const center = w * .5;
    const sky = ctx.createLinearGradient(0, 0, 0, horizon);
    sky.addColorStop(0, "#414d5b");
    sky.addColorStop(1, "#81909b");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    const cloudW = Math.max(30, w * .048);
    ctx.fillStyle = "#b7c1c44d";
    for (const [x,y,span] of [[.09,.21,2],[.39,.16,1.5],[.74,.23,2.6],[.83,.11,1.4]]) {
      ctx.fillRect(w*x, h*y, cloudW * span, h*.019);
      ctx.fillRect(w*x+cloudW*.32, h*(y-.014), cloudW * (span-.6), h*.014);
    }

    const colors = ["#3c3e40", "#424447", "#393d40", "#454749", "#4b4d50"];
    ctx.fillStyle = "#2e3235";
    ctx.fillRect(0, horizon - 1, w, h - horizon + 1);
    function ground(x, z) {
      const near = 1 / z;
      return [center + w * .15 * x * near, horizon + h * .61 * near];
    }
    for (let z = 24; z >= 1; z--) {
      for (let x = -28; x < 28; x++) {
        const points = [ground(x,z), ground(x+1,z), ground(x+1,z+1), ground(x,z+1)];
        if (points.every(([px]) => px < 0) || points.every(([px]) => px > w)) continue;
        fill(ctx, colors[mod(x * 13 + z * 7 + x * z, colors.length)], points);
        ctx.strokeStyle = "#262b2f8c";
        ctx.lineWidth = 1;
        ctx.stroke();
      }
    }

    const wallHeight = h * .19;
    const blockHeight = wallHeight / 6;
    const blockWidth = Math.max(22, w / 26);
    const left = center - w * .38;
    const right = center + w * .38;
    for (let row = 0; row < 6; row++) {
      for (let col = -1; col * blockWidth < right-left; col++) {
        const start = left + col * blockWidth + (row % 2) * blockWidth / 2;
        const x = Math.max(left, start);
        const edge = Math.min(right, start + blockWidth - 1);
        if (edge <= x) continue;
        if (row === 0 && col % 2 === 0) continue;
        const y = horizon - wallHeight + row * blockHeight;
        ctx.fillStyle = colors[mod(3 * col + row, colors.length)];
        ctx.fillRect(x, y, edge - x, blockHeight - 1);
        ctx.fillStyle = "#959c9e20";
        ctx.fillRect(x, y, edge - x, 1);
      }
    }
    ctx.fillStyle = "#1a2024";
    ctx.fillRect(center - blockWidth * .65, horizon - 3.5 * blockHeight, blockWidth * 1.3, 3.5 * blockHeight);
    const foreground = ctx.createLinearGradient(0, horizon, 0, h);
    foreground.addColorStop(0, "#12161a00");
    foreground.addColorStop(1, "#11151961");
    ctx.fillStyle = foreground;
    ctx.fillRect(0, horizon, w, h - horizon);
  }

  function bindSkin() {
    const key = "rimvisuals-loader-skin";
    const input = document.getElementById("skin-file");
    const slim = document.getElementById("slim-skin");
    const reset = document.getElementById("reset-skin");
    const status = document.getElementById("skin-status");
    const label = document.getElementById("skin-label");
    let avatar = null;
    let revision = 0;
    const store = () => {
      try {
        if (avatar) localStorage.setItem(key, JSON.stringify({src:avatar.src,slim:slim.checked}));
        else localStorage.removeItem(key);
      } catch { /* The current preview remains usable without local storage. */ }
    };
    function update() {
      reset.disabled = !avatar;
      slim.closest("label").hidden = avatar?.height !== 64;
      label.textContent = avatar ? "Выбранный скин" : "Хацунэ Мику";
      paintCharacter(avatar ? {...avatar,slim:slim.checked} : null);
    }
    async function decode(src) {
      if (typeof src !== "string" || src.length > 90000 || !src.startsWith("data:image/png;base64,iVBORw0KGgo")) throw Error();
      const headers = Uint8Array.from(atob(src.slice(22,62)),byte=>byte.charCodeAt(0));
      const view = new DataView(headers.buffer);
      const width = view.getUint32(16), height = view.getUint32(20);
      if (width !== 64 || (height !== 32 && height !== 64)) throw Error();
      const image = new Image();
      image.src = src;
      await image.decode();
      if (image.naturalWidth !== width || image.naturalHeight !== height) throw Error();
      const sample = document.createElement("canvas");
      sample.width=width;
      sample.height=height;
      const ctx=sample.getContext("2d");
      ctx.drawImage(image,0,0);
      return {src,height,pixels:ctx.getImageData(0,0,width,height).data};
    }
    document.getElementById("choose-skin").addEventListener("click", () => input.click());
    input.addEventListener("change", async () => {
      const file = input.files[0];
      input.value = "";
      if (!file) return;
      const issued = ++revision;
      try {
        if (file.size > 65536) throw Error();
        const raw = new Uint8Array(await file.arrayBuffer());
        const opened = await decode("data:image/png;base64,"+btoa(String.fromCharCode(...raw)));
        if (revision !== issued) return;
        avatar = opened;
        slim.checked = false;
        update();
        store();
        status.textContent = "Скин сохранён для Loader.";
      } catch {
        if (revision === issued) status.textContent = "Выбери скин в PNG 64 × 64 или 64 × 32.";
      }
    });
    slim.addEventListener("change", () => { update(); store(); });
    reset.addEventListener("click", () => {
      revision++;
      avatar = null;
      slim.checked = false;
      update();
      store();
      status.textContent = "Возвращена модель Мику.";
    });
    update();
    try {
      const saved=JSON.parse(localStorage.getItem(key));
      if (saved) decode(saved.src).then(opened => {
        if (revision) return;
        avatar=opened;
        slim.checked = saved.slim === true;
        update();
      }).catch(() => {});
    } catch { /* An invalid stored preview leaves the default character. */ }
  }

  bindSkin();
  const courtyard = document.getElementById("courtyard");
  new ResizeObserver(() => paintCourtyard(courtyard)).observe(courtyard);
})();
