// Equivalent generated instanced quads. This experiment is separate from Three's spheres.
export async function rawKernel(page, n, backend) {
  return page.evaluate(
    async ({ n, backend }) => {
      const canvas = document.createElement("canvas");
      canvas.width = 800;
      canvas.height = 600;
      canvas.style.cssText =
        "position:fixed;top:0;left:0;width:800px;height:600px;z-index:99999";
      document.body.appendChild(canvas);
      const start = performance.now(),
        positions = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) {
        positions[i * 3] = Math.cos(i * 2.399963) * Math.sqrt(i / n) * 0.9;
        positions[i * 3 + 1] = Math.sin(i * 2.399963) * Math.sqrt(i / n) * 0.9;
        positions[i * 3 + 2] = 0;
      }
      let device, gl, program, vertex, fragment, buffer, uniform, context;
      try {
        let draw, renderer;
        if (backend === "webgpu") {
          const adapter = await navigator.gpu?.requestAdapter();
          if (!adapter)
            return {
              nodes: n,
              backend,
              status: "unavailable",
              reason: "No normal WebGPU adapter",
            };
          device = await adapter.requestDevice();
          context = canvas.getContext("webgpu");
          const format = navigator.gpu.getPreferredCanvasFormat();
          context.configure({ device, format, alphaMode: "opaque" });
          const module = device.createShaderModule({
            code: [
              "struct U { value:vec4<f32> }; @group(0) @binding(0) var<uniform> u:U;",
              "@vertex fn vs(@location(0) p:vec3<f32>, @builtin(vertex_index) v:u32)->@builtin(position) vec4<f32>{",
              "let corners=array<vec2<f32>,6>(vec2(-1.,-1.),vec2(1.,-1.),vec2(-1.,1.),vec2(-1.,1.),vec2(1.,-1.),vec2(1.,1.));",
              "let c=cos(u.value.x);let s=sin(u.value.x);let rotated=vec2(p.x*c-p.y*s,p.x*s+p.y*c);return vec4(rotated+corners[v]*0.004,0.5,1.);}",
              "@fragment fn fs()->@location(0) vec4<f32>{return vec4(0.2,0.75,0.7,1.);}",
            ].join("\n"),
          });
          const compilation = await module.getCompilationInfo();
          if (compilation.messages.some((m) => m.type === "error"))
            throw Error("WebGPU shader compilation failed");
          const pipeline = await device.createRenderPipelineAsync({
            layout: "auto",
            vertex: {
              module,
              entryPoint: "vs",
              buffers: [
                {
                  arrayStride: 12,
                  stepMode: "instance",
                  attributes: [
                    { shaderLocation: 0, offset: 0, format: "float32x3" },
                  ],
                },
              ],
            },
            fragment: { module, entryPoint: "fs", targets: [{ format }] },
            primitive: { topology: "triangle-list" },
          });
          buffer = device.createBuffer({
            size: positions.byteLength,
            usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST,
          });
          uniform = device.createBuffer({
            size: 16,
            usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
          });
          device.queue.writeBuffer(buffer, 0, positions);
          const group = device.createBindGroup({
            layout: pipeline.getBindGroupLayout(0),
            entries: [{ binding: 0, resource: { buffer: uniform } }],
          });
          draw = async (angle) => {
            device.queue.writeBuffer(
              uniform,
              0,
              new Float32Array([angle, 0, 0, 0]),
            );
            const encoder = device.createCommandEncoder(),
              pass = encoder.beginRenderPass({
                colorAttachments: [
                  {
                    view: context.getCurrentTexture().createView(),
                    clearValue: { r: 0, g: 0, b: 0, a: 1 },
                    loadOp: "clear",
                    storeOp: "store",
                  },
                ],
              });
            pass.setPipeline(pipeline);
            pass.setBindGroup(0, group);
            pass.setVertexBuffer(0, buffer);
            pass.draw(6, n);
            pass.end();
            device.queue.submit([encoder.finish()]);
            await device.queue.onSubmittedWorkDone();
          };
          renderer = {
            vendor: adapter.info?.vendor,
            architecture: adapter.info?.architecture,
            description: adapter.info?.description,
          };
        } else {
          gl = canvas.getContext("webgl2", { antialias: false });
          if (!gl)
            return {
              nodes: n,
              backend,
              status: "unavailable",
              reason: "No WebGL2 context",
            };
          const compile = (type, source) => {
            const shader = gl.createShader(type);
            gl.shaderSource(shader, source);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS))
              throw Error("WebGL shader compilation failed");
            return shader;
          };
          vertex = compile(
            gl.VERTEX_SHADER,
            [
              "#version 300 es",
              "precision highp float;layout(location=0) in vec3 p;uniform float angle;",
              "const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(-1,1),vec2(-1,1),vec2(1,-1),vec2(1,1));",
              "void main(){float c=cos(angle),s=sin(angle);vec2 rotated=vec2(p.x*c-p.y*s,p.x*s+p.y*c);gl_Position=vec4(rotated+corners[gl_VertexID]*0.004,0,1);}",
            ].join("\n"),
          );
          fragment = compile(
            gl.FRAGMENT_SHADER,
            [
              "#version 300 es",
              "precision highp float;out vec4 color;void main(){color=vec4(0.2,0.75,0.7,1.);}",
            ].join("\n"),
          );
          program = gl.createProgram();
          gl.attachShader(program, vertex);
          gl.attachShader(program, fragment);
          gl.linkProgram(program);
          if (!gl.getProgramParameter(program, gl.LINK_STATUS))
            throw Error("WebGL linking failed");
          gl.useProgram(program);
          buffer = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
          gl.bufferData(gl.ARRAY_BUFFER, positions, gl.STATIC_DRAW);
          gl.enableVertexAttribArray(0);
          gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0);
          gl.vertexAttribDivisor(0, 1);
          const angleLocation = gl.getUniformLocation(program, "angle");
          draw = async (angle) => {
            gl.clear(gl.COLOR_BUFFER_BIT);
            gl.uniform1f(angleLocation, angle);
            gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n);
            gl.finish();
          };
          const debug = gl.getExtension("WEBGL_debug_renderer_info");
          renderer = {
            renderer: debug
              ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)
              : gl.getParameter(gl.RENDERER),
          };
        }
        await draw(0);
        const load_ms = performance.now() - start;
        const work = [],
          intervals = [];
        let last = performance.now();
        for (let i = 0; i < 120; i++) {
          await new Promise((resolve) => requestAnimationFrame(resolve));
          const now = performance.now();
          intervals.push(now - last);
          last = now;
          const before = performance.now();
          await draw(i * 0.012);
          work.push(performance.now() - before);
        }
        const median = (values) =>
          values.slice(5).sort((a, b) => a - b)[
            Math.floor((values.length - 5) / 2)
          ];
        return {
          nodes: n,
          backend,
          status: "measured",
          load_ms,
          median_frame_ms: median(intervals),
          median_fps: 1000 / median(intervals),
          synchronized_draw_ms: median(work),
          frames: 120,
          buffer_bytes: positions.byteLength,
          renderer,
          gpu_memory_bytes: null,
          gpu_utilization_percent: null,
        };
      } catch (error) {
        return { nodes: n, backend, status: "failed", reason: error.message };
      } finally {
        if (device) {
          buffer?.destroy();
          uniform?.destroy();
          context?.unconfigure();
          device.destroy();
        }
        if (gl) {
          if (buffer) gl.deleteBuffer(buffer);
          if (vertex) gl.deleteShader(vertex);
          if (fragment) gl.deleteShader(fragment);
          if (program) gl.deleteProgram(program);
          gl.getExtension("WEBGL_lose_context")?.loseContext();
        }
        canvas.remove();
      }
    },
    { n, backend },
  );
}
