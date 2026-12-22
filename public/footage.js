/* Shrinks photos and videos on the customer's device, then uploads one at a time. */
(function () {
  var form = document.getElementById('uf'), go = document.getElementById('go'),
      list = document.getElementById('list'), msg = document.getElementById('msg');

  function rename(name, ext) { return name.replace(/\.[^.]*$/, '') + ext; }

  function shrinkPhoto(file) {
    return new Promise(function (done) {
      var img = new Image(), url = URL.createObjectURL(file);
      img.onload = function () {
        var s = Math.min(1, 2000 / Math.max(img.naturalWidth, img.naturalHeight));
        var c = document.createElement('canvas');
        c.width = Math.round(img.naturalWidth * s); c.height = Math.round(img.naturalHeight * s);
        c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        c.toBlob(function (b) {
          done(b && b.size < file.size ? { blob: b, name: rename(file.name, '.jpg') } : { blob: file, name: file.name });
        }, 'image/jpeg', 0.82);
      };
      img.onerror = function () { URL.revokeObjectURL(url); done({ blob: file, name: file.name }); };
      img.src = url;
    });
  }

  /* Replays the clip into a 720p recorder. Any problem sends the original instead. */
  function shrinkVideo(file, audio, progress) {
    var original = { blob: file, name: file.name };
    if (file.size < 15 * 1048576 || !window.MediaRecorder || !HTMLCanvasElement.prototype.captureStream) return Promise.resolve(original);
    var type = ['video/mp4;codecs=avc1,mp4a', 'video/mp4', 'video/webm;codecs=vp8,opus', 'video/webm']
      .filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0];
    if (!type) return Promise.resolve(original);
    return new Promise(function (done) {
      var v = document.createElement('video'), url = URL.createObjectURL(file), rec, timer, over = false, last = -1, stuck = 0, parts = [];
      function finish(result) {
        if (over) return; over = true; clearInterval(timer); v.pause(); URL.revokeObjectURL(url); done(result);
      }
      function fail() { if (rec && rec.state !== 'inactive') { rec.onstop = null; rec.stop(); } finish(original); }
      v.playsInline = true; v.preload = 'auto'; v.onerror = fail;
      v.onloadedmetadata = function () {
        var s = Math.min(1, 1280 / Math.max(v.videoWidth, v.videoHeight));
        var c = document.createElement('canvas');
        c.width = Math.round(v.videoWidth * s / 2) * 2; c.height = Math.round(v.videoHeight * s / 2) * 2;
        if (!c.width || !c.height) return fail();
        var g = c.getContext('2d'), stream = c.captureStream(30);
        try {
          /* route sound into the recording without playing it out loud */
          if (!audio) return fail();
          var dest = audio.createMediaStreamDestination();
          audio.createMediaElementSource(v).connect(dest);
          dest.stream.getAudioTracks().forEach(function (t) { stream.addTrack(t); });
          rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 2000000 });
        } catch (e) { return fail(); }
        rec.ondataavailable = function (e) { if (e.data.size) parts.push(e.data); };
        rec.onstop = function () {
          var b = new Blob(parts, { type: type.split(';')[0] });
          finish(b.size && b.size < file.size ? { blob: b, name: rename(file.name, type.indexOf('mp4') > 0 ? '.mp4' : '.webm') } : original);
        };
        v.onended = function () { if (rec.state !== 'inactive') rec.stop(); };
        v.play().then(function () {
          rec.start(1000);
          (function draw() { if (over) return; g.drawImage(v, 0, 0, c.width, c.height); requestAnimationFrame(draw); })();
          timer = setInterval(function () {
            stuck = v.currentTime === last ? stuck + 1 : 0; last = v.currentTime;
            if (stuck >= 8 || document.hidden) return fail();
            if (v.duration) progress(Math.round(100 * v.currentTime / v.duration));
          }, 1000);
        }, fail);
      };
      v.src = url;
    });
  }

  function send(item, progress) {
    return new Promise(function (done, reject) {
      var data = new FormData(), x = new XMLHttpRequest();
      data.append('ft', form.ft.value);
      data.append('last_name', form.last_name.value);
      data.append('number', form.number.value);
      data.append('file', item.blob, item.name);
      x.open('POST', '/upload-footage/file');
      x.upload.onprogress = function (e) { if (e.lengthComputable) progress(Math.round(100 * e.loaded / e.total)); };
      x.onload = function () {
        var r = {}; try { r = JSON.parse(x.responseText); } catch (e) {}
        if (x.status === 200 && r.ok) done(); else reject(r.error || 'Upload failed. Try again.');
      };
      x.onerror = function () { reject('Connection lost. Try again.'); };
      x.send(data);
    });
  }

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var files = Array.prototype.slice.call(document.getElementById('fs').files, 0, 20);
    if (!files.length) return;
    var Ctx = window.AudioContext || window.webkitAudioContext, audio = Ctx ? new Ctx() : null;
    if (audio) audio.resume();
    go.disabled = true; go.textContent = 'Uploading, keep this page open...';
    msg.className = 'msg'; list.textContent = '';
    var sent = 0, chain = Promise.resolve();
    files.forEach(function (file) {
      var li = document.createElement('li'); li.textContent = file.name + ' - waiting'; list.appendChild(li);
      function say(t) { li.textContent = file.name + ' - ' + t; }
      chain = chain.then(function () {
        say('compressing');
        var shrink = /^video\//.test(file.type) ? shrinkVideo(file, audio, function (p) { say('compressing ' + p + '%'); }) : shrinkPhoto(file);
        return shrink.then(function (item) {
          if (item.blob.size > 150 * 1048576) return Promise.reject('That file is over 150 MB. Send a shorter clip.');
          return send(item, function (p) { say('uploading ' + p + '%'); });
        }).then(function () { sent++; say('sent \u2713'); }, function (err) { say(String(err)); });
      });
    });
    chain.then(function () {
      go.disabled = false; go.textContent = 'Upload';
      if (audio) audio.close();
      msg.className = 'msg ' + (sent === files.length ? 'ok' : 'bad');
      msg.textContent = sent + ' of ' + files.length + ' sent to work order ' + form.number.value + '.';
      if (sent === files.length) document.getElementById('fs').value = '';
    });
  });
})();
