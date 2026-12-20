// Combinational dispatch guard. All requests have already passed arbitration.
// Integer microjoules remaining in the current epoch are provided upstream.
module d15_spend (
    input  wire [12:0] available, fg_request, ai_request,
    input  wire [15:0] room,
    output wire [12:0] fg, ai,
    output wire [15:0] remaining
);
    wire [12:0] f_slots = fg_request < available ? fg_request : available;
    // 5 * 52429 = 2^18 + 1. The reciprocal is exact after truncation for u16.
    wire [31:0] product = {16'd0, room} * 32'd52429;
    wire [13:0] affordable = product[31:18];
    assign fg = affordable < {1'b0, f_slots} ? affordable[12:0] : f_slots;
    wire [15:0] paid = {3'd0, fg} + {1'b0, fg, 2'd0};
    wire [15:0] left = room - paid;
    wire [12:0] spare = available - fg;
    wire [12:0] a_slots = ai_request < spare ? ai_request : spare;
    assign ai = left[15:3] < a_slots ? left[15:3] : a_slots;
    assign remaining = left - {ai, 3'd0};
endmodule
