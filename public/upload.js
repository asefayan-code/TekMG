// Shrinks pictures and video in the browser, then puts each one on the work order.
(function () {
  var MAX = 60 * 1024 * 1024, MAX_SECONDS = 300;
  var wo = document.getElementById('wo'), nm = document.getElementById('nm');
  var input = document.getElementById('files'), pick = document.getElementById('pick'), list = document.getElementById('list');
  var queue = Promise.resolve(), audio = null;

  function ready() {
    var ok = /\d/.test(wo.value) && nm.value.trim().length > 1;
    input.disabled = !ok; pick.classList.toggle('off', !ok);
  }
  wo.oninput = nm.oninput = ready; ready();

  function photo(file) {
    return new Promise(function (ok, bad) {
      var img = new Image(), url = URL.createObjectURL(file);
      img.onload = function () {
        var s = Math.min(1, 1800 / Math.max(img.width, img.height)), cv = document.createElement('canvas');
        cv.width = Math.round(img.width * s); cv.height = Math.round(img.height * s);
        cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
        URL.revokeObjectURL(url);
        cv.toBlob(function (b) { b ? ok(b) : bad(new Error('Could not shrink this picture.')); }, 'image/jpeg', 0.85);
      };
      img.onerror = function () { URL.revokeObjectURL(url); bad(new Error('This browser cannot open this picture. Save it as JPG and try again.')); };
      img.src = url;
    });
  }

  // Plays the clip once and records a smaller copy (takes as long as the clip).
  function video(file, say) {
    var original = function () {
      if (file.size > MAX) throw new Error('This video is too large and this browser cannot shrink it (60 MB max).');
      return file;
    };
    var type = ['video/mp4', 'video/webm;codecs=vp8,opus', 'video/webm'].find(function (t) {
      return window.MediaRecorder && MediaRecorder.isTypeSupported(t);
    });
    if (!type || !HTMLCanvasElement.prototype.captureStream) return Promise.resolve().then(original);
    return new Promise(function (ok, bad) {
      var v = document.createElement('video'), url = URL.createObjectURL(file), node = null;
      var done = function (fn) { URL.revokeObjectURL(url); if (node) node.disconnect(); try { ok(fn()); } catch (e) { bad(e); } };
      v.playsInline = true; v.preload = 'auto';
      v.onerror = function () { done(original); };
      v.onloadedmetadata = function () {
        if (v.duration > MAX_SECONDS) return done(function () { throw new Error('Videos can be 5 minutes at most.'); });
        var s = Math.min(1, 1280 / Math.max(v.videoWidth, v.videoHeight)), cv = document.createElement('canvas');
        cv.width = Math.round(v.videoWidth * s / 2) * 2; cv.height = Math.round(v.videoHeight * s / 2) * 2;
        var g = cv.getContext('2d'), stream = cv.captureStream(30);
        try {
          node = audio.createMediaElementSource(v);
          var out = audio.createMediaStreamDestination(); node.connect(out);
          out.stream.getAudioTracks().forEach(function (t) { stream.addTrack(t); });
        } catch (e) { v.muted = true; }
        var rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 1500000, audioBitsPerSecond: 64000 });
        var parts = [];
        rec.ondataavailable = function (e) { if (e.data.size) parts.push(e.data); };
        rec.onstop = function () {
          var b = new Blob(parts, { type: type.split(';')[0] });
          done(function () { return b.size && (b.size < file.size) && b.size <= MAX ? b : original(); });
        };
        var draw = function () {
          g.drawImage(v, 0, 0, cv.width, cv.height);
          if (v.duration) say('Making the video smaller… ' + Math.min(100, Math.round(100 * v.currentTime / v.duration)) + '%. Keep this page open.');
          if (!v.ended && rec.state === 'recording') requestAnimationFrame(draw);
        };
        v.onended = function () { if (rec.state !== 'inactive') rec.stop(); };
        v.play().then(function () { rec.start(1000); draw(); }, function () { done(original); });
      };
      v.src = url;
    });
  }

  function send(file, number, name) {
    var li = document.createElement('li'); list.appendChild(li);
    var say = function (t, cls) { li.textContent = file.name + ': ' + t; li.className = cls || ''; };
    say('Waiting…');
    queue = queue.then(function () {
      say('Making it smaller…');
      var isVideo = /^video\//.test(file.type) || /\.(mp4|mov|m4v|webm)$/i.test(file.name);
      return (isVideo ? video(file, say) : photo(file)).then(function (blob) {
        say('Uploading…');
        var fd = new FormData();
        fd.append('work_order', number); fd.append('name', name); fd.append('file', blob, file.name);
        return fetch('/upload/file', { method: 'POST', body: fd });
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) {
          if (!r.ok) throw new Error(d.error || 'Upload failed. Try again.');
          say('Uploaded to work order #' + d.workOrder, 'ok');
        });
      }).catch(function (e) { say(e.message, 'bad'); });
    });
  }

  input.onchange = function () {
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (Ctx) { audio = audio || new Ctx(); audio.resume(); }
    var number = wo.value.trim(), name = nm.value.trim();
    Array.prototype.forEach.call(input.files, function (f) { send(f, number, name); });
    input.value = '';
  };
})();
