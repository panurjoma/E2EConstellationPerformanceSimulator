import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { AssistantReply, StudyRequest } from "../../api/types";
import { fakeClient, VALID_REPORT } from "../../test/fixtures";
import { AssistantPanel } from "./AssistantPanel";

const STUDY: StudyRequest = { scenario: { a: 1 }, plan: { b: 2 }, time_base: { c: 3 } };
const PROPOSAL: AssistantReply = { reply: "Here is the study.", proposal: { ...STUDY }, validation: VALID_REPORT, errors: [] };

const textBox = () => screen.getByRole("textbox", { name: "Message to the assistant" });
const button = (name: string) => screen.getByRole("button", { name });

function send(text: string) {
  fireEvent.change(textBox(), { target: { value: text } });
  fireEvent.click(button("Send"));
}

describe("AssistantPanel", () => {
  it("sends the message with the draft and shows the conversation", async () => {
    let resolve: (reply: AssistantReply) => void = () => undefined;
    const assistant = vi.fn(() => new Promise<AssistantReply>((done) => (resolve = done)));
    render(<AssistantPanel client={fakeClient({ assistant })} draft={STUDY} onLoad={vi.fn()} />);
    expect(button("Send")).toHaveProperty("disabled", true);
    expect(button("New conversation")).toHaveProperty("disabled", true);

    send("  Add a gateway  ");

    expect(assistant).toHaveBeenCalledWith({ message: "Add a gateway", draft: STUDY });
    expect(textBox()).toHaveProperty("value", "");
    expect(button("Thinking…")).toHaveProperty("disabled", true);
    resolve({ reply: "Which city?", proposal: null, validation: null, errors: [] });
    const log = await screen.findByRole("list", { name: "Assistant conversation" });
    await waitFor(() => expect(within(log).getByText("Which city?")).toBeTruthy());
    expect(within(log).getByText("Add a gateway")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Load into builder" })).toBeNull();
  });

  it("loads a valid proposal into the builder", async () => {
    const onLoad = vi.fn();
    render(<AssistantPanel client={fakeClient({ assistant: () => Promise.resolve(PROPOSAL) })} draft={null} onLoad={onLoad} />);
    send("Make a study");
    fireEvent.click(await screen.findByRole("button", { name: "Load into builder" }));
    expect(screen.getByText("Proposed study is valid with 1 warning")).toBeTruthy();
    expect(onLoad).toHaveBeenCalledWith(STUDY);
  });

  it("explains a proposal that does not parse without offering to load it", async () => {
    const reply: AssistantReply = { reply: "Try this.", proposal: { plan: {} }, validation: null, errors: ["missing key 'scenario'"] };
    render(<AssistantPanel client={fakeClient({ assistant: () => Promise.resolve(reply) })} draft={null} onLoad={vi.fn()} />);
    send("Make a study");
    expect(await screen.findByText("Proposal does not parse: missing key 'scenario'")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Load into builder" })).toBeNull();
  });

  it("shows an unavailable assistant as an error turn", async () => {
    const assistant = () => Promise.reject(new Error("Copilot SDK not installed"));
    render(<AssistantPanel client={fakeClient({ assistant })} draft={null} onLoad={vi.fn()} />);
    send("Hello");
    expect(await screen.findByText("Copilot SDK not installed")).toBeTruthy();
  });

  it("ignores a blank message", () => {
    const assistant = vi.fn(() => Promise.resolve(PROPOSAL));
    render(<AssistantPanel client={fakeClient({ assistant })} draft={null} onLoad={vi.fn()} />);
    fireEvent.change(textBox(), { target: { value: "   " } });
    fireEvent.submit(textBox().closest("form")!);
    expect(assistant).not.toHaveBeenCalled();
  });

  it("starts a new conversation, or reports why it cannot", async () => {
    const resetAssistant = vi.fn().mockRejectedValueOnce(new Error("Copilot is not signed in")).mockResolvedValue(undefined);
    render(<AssistantPanel client={fakeClient({ resetAssistant })} draft={null} onLoad={vi.fn()} />);
    send("Hello");
    await screen.findByText("Hello.");
    fireEvent.click(button("New conversation"));
    expect(await screen.findByText("Copilot is not signed in")).toBeTruthy();
    fireEvent.click(button("New conversation"));
    await waitFor(() => expect(screen.queryByRole("list", { name: "Assistant conversation" })).toBeNull());
    expect(resetAssistant).toHaveBeenCalledTimes(2);
  });
});
