let stopUploadedPreview = () => {};

async function previewUploadedPDF(container, url, {firstPageImage, status}) {
  stopUploadedPreview();
  let stopped = false;
  let loader;
  let observer;
  let firstPageDeadline;
  let activeRender;
  const visible = new Set();
  const rendered = new Set();
  const pages = [];
  let painting = false;

  stopUploadedPreview = () => {
    stopped = true;
    clearTimeout(firstPageDeadline);
    observer?.disconnect();
    activeRender?.cancel();
    if (loader) void loader.destroy().catch(() => {});
    for (const slot of rendered) slot.querySelector('canvas')?.remove();
  };

  firstPageDeadline = setTimeout(() => {
    if (stopped || !container.isConnected) return;
    status.textContent = 'PDF 加载时间较长。';
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = '在此页打开 PDF';
    button.onclick = () => {
      stopUploadedPreview();
      const frame = document.createElement('iframe');
      frame.title = '在线阅读 PDF';
      frame.src = url;
      frame.style.cssText = 'width:100%;height:78vh;border:0';
      container.replaceChildren(frame);
      status.textContent = 'PDF 阅读';
    };
    status.append(' ',button);
  }, 12000);

  try {
    const pdfjs = await import('/pdf.js');
    if (stopped || !container.isConnected) return;
    pdfjs.GlobalWorkerOptions.workerSrc = '/worker.js';
    loader = pdfjs.getDocument({
      url,
      rangeChunkSize: 262144,
      isEvalSupported: false,
      wasmUrl: location.origin + '/wasm/'
    });
    const pdf = await loader.promise;
    if (stopped || !container.isConnected) return;
    const first = await pdf.getPage(1);
    if (stopped || !container.isConnected) return;
    const firstSize = first.getViewport({scale: 1});
    const initialRatio = firstSize.width / firstSize.height;

    async function paintVisible() {
      if (painting || stopped) return;
      painting = true;
      try {
        for (const index of visible) {
          const slot = pages[index];
          if (stopped) break;
          if (!slot || rendered.has(slot)) continue;
          const page = index === 0 ? first : await pdf.getPage(index + 1);
          if (stopped || !visible.has(index)) continue;
          const natural = page.getViewport({scale: 1});
          const width = Math.min(2400, slot.clientWidth * Math.max(1.5, devicePixelRatio));
          if (!width) continue;
          const viewport = page.getViewport({scale: width / natural.width});
          const canvas = document.createElement('canvas');
          canvas.width = Math.ceil(viewport.width);
          canvas.height = Math.ceil(viewport.height);
          canvas.setAttribute('role', 'img');
          canvas.setAttribute('aria-label', '第 ' + (index + 1) + ' 页');
          activeRender = page.render({canvasContext: canvas.getContext('2d'), viewport});
          await activeRender.promise;
          if (stopped || !visible.has(index)) continue;
          slot.style.aspectRatio = natural.width + ' / ' + natural.height;
          slot.replaceChildren(canvas);
          rendered.add(slot);
          if (index === 0) {
            clearTimeout(firstPageDeadline);
            status.textContent = pdf.numPages + ' 页';
          }
        }
      } catch {
        if (!stopped) status.textContent = '部分页面暂未显示，可打开原始 PDF。';
      } finally {
        painting = false;
        activeRender = undefined;
      }
    }

    const fragment = document.createDocumentFragment();
    for (let index = 0; index < pdf.numPages; index++) {
      const slot = document.createElement('div');
      slot.className = 'pdf-page-slot';
      slot.style.aspectRatio = initialRatio;
      slot.dataset.page = String(index);
      pages.push(slot);
      if (index === 0 && firstPageImage) slot.append(firstPageImage);
      fragment.append(slot);
    }
    container.replaceChildren(fragment);
    status.textContent = pdf.numPages + ' 页';
    observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        const index = Number(entry.target.dataset.page);
        if (entry.isIntersecting) {
          visible.add(index);
        } else {
          visible.delete(index);
          if (rendered.delete(entry.target)) entry.target.replaceChildren();
        }
      }
      void paintVisible();
    }, {rootMargin: '500px 0px'});
    for (const slot of pages) observer.observe(slot);
  } catch {
    if (!stopped && container.isConnected) status.textContent = '预览暂时不可用，可打开原始 PDF。';
  }
}
