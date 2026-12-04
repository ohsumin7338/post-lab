// 앱이 시작되지 못했을 때 빈 화면 대신 이유와 방법을 알려 준다.
// 모듈이 막히거나 빠져도 동작해야 하므로 이 파일만 일반 스크립트로 둔다.
(function () {
  function show(message, retry) {
    if (document.documentElement.dataset.ready || document.querySelector('.boot-message')) return;
    var box = document.createElement('div');
    var p = document.createElement('p');
    box.className = 'boot-message';
    box.setAttribute('role', 'alert');
    p.textContent = message;
    box.appendChild(p);
    if (retry) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'btn primary';
      b.textContent = '새로고침';
      b.addEventListener('click', function () { location.reload(); });
      box.appendChild(b);
    }
    document.body.appendChild(box);
  }
  if (location.protocol === 'file:') {
    show('POST LAB은 파일을 바로 열면 동작하지 않습니다. 이 폴더에서 "python tools/serve.py"를 실행한 뒤 http://localhost:4173 으로 접속해 주세요.', false);
    return;
  }
  // 모듈 파일을 하나라도 받지 못하면 script 요소에 error가 생긴다.
  addEventListener('error', function (e) {
    if (e.target && e.target.tagName === 'SCRIPT') {
      show('연결이 끊겨 일부 파일을 받지 못했습니다. 새로고침하면 다시 시도합니다. 저장한 템플릿은 그대로 있습니다.', true);
    }
  }, true);
})();
