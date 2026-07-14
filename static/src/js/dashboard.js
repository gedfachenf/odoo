/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";

export class LibraryDashboard extends Component {
    static template = "library_management.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        // useState makes the object reactive — OWL 2 re-renders when any
        // property is assigned, which Object.assign on a plain object does not.
        this.state = useState({
            totalBooks: 0,
            availableBooks: 0,
            borrowedBooks: 0,
            overdueBooks: 0,
            totalMembers: 0,
            recentBorrows: [],
        });

        onWillStart(() => this.fetchData());
    }

    async fetchData() {
        const [totalBooks, availableBooks, borrowedBooks, overdueBooks, totalMembers] =
            await Promise.all([
                this.orm.searchCount("library.book", []),
                this.orm.searchCount("library.book", [["state", "=", "available"]]),
                this.orm.searchCount("library.book", [["state", "=", "borrowed"]]),
                this.orm.searchCount("library.borrow", [["state", "=", "overdue"]]),
                this.orm.searchCount("library.member", [["state", "=", "active"]]),
            ]);

        const recentBorrows = await this.orm.searchRead(
            "library.borrow",
            [],
            ["ref", "book_id", "member_id", "borrow_date", "due_date", "state"],
            { limit: 10, order: "borrow_date desc" }
        );

        // Assign individual properties so OWL's reactivity proxy tracks each change.
        this.state.totalBooks = totalBooks;
        this.state.availableBooks = availableBooks;
        this.state.borrowedBooks = borrowedBooks;
        this.state.overdueBooks = overdueBooks;
        this.state.totalMembers = totalMembers;
        this.state.recentBorrows = recentBorrows;
    }

    openBooks() {
        this.action.doAction("library_management.library_book_action");
    }

    openBorrows() {
        this.action.doAction("library_management.library_borrow_action");
    }

    openOverdue() {
        this.action.doAction("library_management.library_borrow_action_overdue");
    }
}

registry.category("actions").add("library_dashboard", LibraryDashboard);