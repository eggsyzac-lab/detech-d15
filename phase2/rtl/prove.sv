module prove_spend (
    input wire [12:0] available, fg_request, ai_request,
    input wire [15:0] room
);
    wire [12:0] fg, ai;
    wire [15:0] remaining;
    d15_spend dut (.*);
    wire [17:0] fg_paid = 18'd5 * fg;
    wire [17:0] total = fg_paid + 18'd8 * ai;
    wire [13:0] issued = {1'b0,fg} + {1'b0,ai};
    always @* begin
        assert(fg <= fg_request && ai <= ai_request);
        assert(issued <= available);
        assert(total <= room);
        assert(total + remaining == {2'b00,room});
        // If either client was clipped, another credit had to be infeasible
        // at its turn. Use wide sums, independent of the reciprocal.
        assert(fg == fg_request || fg == available || fg_paid + 18'd5 > room);
        assert(ai == ai_request || issued == available || total + 18'd8 > room);
    end
endmodule
