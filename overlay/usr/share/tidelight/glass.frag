#version 330 core
uniform sampler2D backdrop;
uniform vec2 origin, panel, desktop, pointer;
uniform float radius, tint, scale, bright, energy, screenPass, inset, dock;
uniform vec3 surface;
uniform float lightPlate;
out vec4 fragment;

float sdf(vec2 p) {
    vec2 q = abs(p) - (panel * .5 - inset - radius);
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

// Reconstruct the filtered tile. The guard band around each lens supplies
// the neighboring texels even when an edge crosses a window boundary.
vec3 frost(vec2 uv, float lod) {
    vec2 stepUV = 0.5 * exp2(lod) / desktop;
    vec3 sum = vec3(0);
    for (int i=0; i<4; ++i) {
        vec2 s = vec2((i & 1)==0 ? 1 : -1, (i & 2)==0 ? 1 : -1);
        vec2 axis = i < 2 ? vec2(s.x,0) : vec2(0,s.x);
        sum += textureLod(backdrop, uv + 2.0 * axis * stepUV, lod).rgb;
        sum += 2.0 * textureLod(backdrop, uv + s * stepUV, lod).rgb;
    }
    return sum / 12.0;
}

void main() {
    vec2 pos = gl_FragCoord.xy;
    if (screenPass > .5) pos.y = panel.y - pos.y;
    vec2 p = pos - .5 * panel;
    float d = sdf(p);
    vec2 grad = vec2(sdf(p + vec2(1,0)) - sdf(p - vec2(1,0)),
                     sdf(p + vec2(0,1)) - sdf(p - vec2(0,1)));
    vec2 normal = grad / max(length(grad), .0001);
    float thickness = clamp(sqrt(panel.x*panel.y)/(155.0*scale), 1.0, 1.9);
    float focus = energy * exp(-distance(pos,pointer)/(46.0*scale));
    float bezel = scale * (5.2 + 2.6*thickness + 1.6*focus);
    float x = clamp(1.0 + d / bezel, 0.0, 1.0);
    float lens = 1.0 - sqrt(max(0.0, 1.0 - x*x));
    vec2 delta = -normal * lens * bezel * (1.85 + .3*focus) * (1.0 - .68*tint);
    vec2 uv = (origin + pos + delta) / desktop;
    float lod = log2(scale) + .12 + tint*2.85 + .55*log2(thickness);
    vec3 ambient = textureLod(backdrop, uv, lod+2.0).rgb;
    float luma = dot(ambient, vec3(.2126,.7152,.0722));
    float detail = length(textureLod(backdrop, uv, lod).rgb - ambient);
    // Calm, dark scenery can carry more color. Attenuate dense text and
    // broad white surfaces smoothly, without switching the foreground ink.
    float density = smoothstep(.035,.44,detail);
    float glare = smoothstep(.28,.92,luma);
    vec3 raw = frost(uv, lod + .97*density + .35*glare);
    if (x > .6 && bright > .5) {
        vec2 offset = .045 * x * (1.0-tint) * delta / desktop;
        raw.r = textureLod(backdrop, uv + offset, lod).r;
        raw.b = textureLod(backdrop, uv - offset, lod).b;
    }
    // Dark regular material. Lock the ink and limit transmitted brightness.
    float transmission = mix(.925,.13,tint) * (1.0 - .54*glare) * (1.0 - .57*density);
    float v = clamp((pos.y-inset) / (panel.y-2.*inset), 0., 1.);
    vec3 body = mix(surface, raw, transmission);
    body += bright * mix(.38,.82,dock) * vec3(.105) * (pow(1.-v,3.) + .32*pow(v,5.));
    body += bright * vec3(.108) * focus;
    float power = dot(body*body,vec3(.2126,.7152,.0722));
    body *= min(1.,sqrt(.13/max(power,.00001)));
    if (lightPlate > .5) {
        // Keep black symbols readable even over the dark side of a split window.
        float clarity = mix(.82,.09,tint) * (1.0 - .48*density);
        body = mix(vec3(.85,.89,.95),raw,clarity);
        float lift = clamp((.62-dot(body,vec3(.2126,.7152,.0722))) /
                           max(.001,1.-dot(body,vec3(.2126,.7152,.0722))),0.,1.);
        body = mix(body,vec3(1.),lift) + bright*.05*focus;
    }
    // The caustic and upper-left specular light are confined to the bezel.
    float angle = x * 1.5707963;
    vec3 n = vec3(normal * sin(angle), cos(angle));
    float spec = pow(max(dot(n, normalize(vec3(-.35,-.85,.40))),0.),3.);
    float rim = 1.0 - smoothstep(0., 1.55*scale, abs(d));
    float gleam = .50 + .50*cos(8.2*pos.x/panel.x + 4.*v);
    // Keep the upper strips quiet. Preserve displacement independently of shine.
    float edge = mix(.085*spec + .04*focus, .07+.29*spec+.10*gleam+.16*focus, dock);
    body += bright * (rim*edge + mix(.008,.052,dock)*pow(x,3.)*mix(vec3(.84),vec3(.55,.84,1.),lightPlate));
    float coverage = 1.-smoothstep(-.55,.55,d);
    float shade = (.26 + .15*min(detail,1.))*exp(-max(0.,sdf(p-vec2(0,2.*scale)))/(2.5*scale));
    float alpha = coverage + (1.-coverage)*shade*screenPass;
    fragment = vec4(body*coverage, alpha);
}
