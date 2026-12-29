const actions =
  "state add scan revoke preview apply search settings rule remove drift undo trash open reveal research export clearIndex clearFeedback category inspect".split(
    " ",
  );
module.exports = function validate(payload) {
  if (
    !payload ||
    !actions.includes(payload.action) ||
    JSON.stringify(payload).length > 5000000
  )
    throw Error("Invalid request");
  if (payload.action === "add" && Object.keys(payload).length !== 1)
    throw Error("Native folder selection required");
  return payload;
};
