// Offline: installed SDK retry policy + HTTP error classifier + fake transport.
import assert from 'node:assert/strict';
import { Effect } from 'effect';
import { RequestExecutor } from '@opencode/ai/route';
import { retryOneShot } from '@opencode/core/model-retry';
import { budgetedFetch, F13_SINGLE_ATTEMPT_MARKER } from '../f13_opencode_guard.mjs';
let total = 0;
for (const status of [503,429,0]) {
  let physical = 0;
  const transport = budgetedFetch(async () => {
    physical++;
    if (!status) throw new Error('ECONNREFUSED');
    return new Response('{"error":{"message":"fixture unavailable"}}',{status});
  });
  const token = `00000000-0000-0000-0000-${String(status).padStart(12,'0')}`;
  const input = {method:'POST',body:JSON.stringify({prompt:`${F13_SINGLE_ATTEMPT_MARKER}:${token}`})};
  const effect = Effect.gen(function* () {
    const response = yield* Effect.promise(() => transport('https://example.invalid',input));
    return yield* RequestExecutor.httpFailure({message:'fixture',url:'https://example.invalid',status:response.status,
      responseHeaders:Object.fromEntries(response.headers),responseBody:yield* Effect.promise(()=>response.text())});
  });
  const result = await Effect.runPromise(Effect.result(effect.pipe(retryOneShot)));
  assert.equal(result._tag,'Failure');
  assert.equal(physical,1,'SDK internal retry escaped central budget');
  assert.equal(result.failure.reason.http.headers['x-should-retry'],'false');
  await transport('https://example.invalid',input);
  assert.equal(physical,1,'Repeated SDK route escaped per-attempt cap');
  total += physical;
}
let classic = 0;
const original = new Response('classic fixture',{status:429});
const transport = budgetedFetch(async()=>{classic++;return original;});
assert.equal(await transport('https://example.invalid',{method:'POST',body:'classic'}),original);
assert.equal(classic,1);
console.log(JSON.stringify({ok:true,cases:3,physical_upstream_calls:total,internal_retries:0,classic_preserved:true}));
