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

    const slate = "#303a43";
    const muted = "#485259";
    const skin = "#b88f73";
    const shoe = "#202327";
    const hair = "#39322f";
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
    cuboid(-3.9, 0, 2.35, 3.65, 1.5, 5, shoe);
    cuboid(.25, 0, 2.35, 3.65, 1.5, 5, shoe);
    cuboid(-3.9, 1.5, 1.9, 3.65, 7, 4, "#394147");
    cuboid(.25, 1.5, 1.9, 3.65, 7, 4, "#43494e");
    cuboid(-4, 8.5, 2.25, 8, 10, 4.6, slate, [
      [.43,.02,.14,.98,"#242c32"],
      [.1,.42,.24,.15,muted],[.68,.42,.23,.15,muted],
      [.13,.75,.22,.12,"#343e46"],[.67,.75,.22,.12,"#343e46"],
    ]);
    cuboid(-7.5, 7.5, 2.0, 3.35, 3, 4, skin);
    cuboid(4.15, 7.5, 2.0, 3.35, 3, 4, skin);
    for (const x of [-7.5, 4.15]) {
      cuboid(x, 10.5, 2, 3.35, 8, 4, slate, [[.06,.34,.88,.13,"#94a29f"],[.06,.49,.88,.08,"#596967"]]);
    }
    cuboid(-3.95, 18.5, 3.95, 7.9, 7.8, 7.9, skin, [
      [0,0,1,.20,hair],[0,.20,.12,.43,hair],[.86,.20,.14,.36,hair],
      [.15,.45,.27,.125,"#eae7df"],[.58,.45,.27,.125,"#eae7df"],
      [.29,.45,.13,.125,"#515e5a"],[.58,.45,.13,.125,"#515e5a"],
      [.39,.67,.23,.12,"#896b5b"],
    ]);
    cuboid(-4.02, 26.12, 4.02, 8.04, .52, 8.04, hair);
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
      label.textContent = avatar ? "Выбранный скин" : "Демонстрационный персонаж";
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
      status.textContent = "Возвращён стандартный персонаж.";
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
